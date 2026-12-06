"""Cliente LLM local com llama-cpp-python dublê (sem carregar o GGUF de verdade)."""

import asyncio
import math
import sys
import threading
import time
from unittest.mock import patch

import pytest

from api.llm_client import LLMError
from api.local_llm import CONTINUATION_MARK, LocalLLMClient
from vision.image import CapturedImage


def _chunk(text):
    return {"choices": [{"delta": {"content": text}}]}


class FakeLlama:
    def __init__(self):
        self.chat_calls = []
        self.completion_calls = []
        self.stream_chunks = []
        self.replies = []
        self.completion_result = {}
        self.closed = 0

    def create_chat_completion(self, **kwargs):
        self.chat_calls.append(kwargs)
        if kwargs.get("stream"):
            return iter(self.stream_chunks)
        return {"choices": [{"message": {"content": self.replies.pop(0)}}]}

    def create_completion(self, **kwargs):
        self.completion_calls.append(kwargs)
        return self.completion_result

    def close(self):
        self.closed += 1


@pytest.fixture
def model_path(tmp_path):
    path = tmp_path / "m.gguf"
    path.write_bytes(b"GGUF")
    return path


def _client(path, llama):
    return LocalLLMClient(path, llama_factory=lambda **_kwargs: llama, auto_download=False)


def test_construcao_nao_carrega_o_modelo(model_path):
    chamadas = []

    def factory(**kwargs):
        chamadas.append(kwargs)
        return FakeLlama()

    LocalLLMClient(model_path, llama_factory=factory, auto_download=False)
    assert chamadas == []


def test_factory_recebe_logits_all_e_verbose(model_path):
    recebido = {}

    def factory(**kwargs):
        recebido.update(kwargs)
        return FakeLlama()

    client = LocalLLMClient(model_path, llama_factory=factory, auto_download=False, n_ctx=512)
    client._load()

    assert recebido["logits_all"] is True
    assert recebido["verbose"] is False
    assert recebido["n_ctx"] == 512


async def test_stream_responde_e_guarda_historico(model_path):
    llama = FakeLlama()
    llama.stream_chunks = [_chunk("Olá"), _chunk(", aluno!")]
    client = _client(model_path, llama)

    tokens = [token async for token in client.send_parts_stream(["Quanto é 2 + 2?"])]

    assert "".join(tokens) == "Olá, aluno!"
    assert client._history == [
        {"role": "user", "content": "Quanto é 2 + 2?"},
        {"role": "assistant", "content": "Olá, aluno!"},
    ]
    assert llama.chat_calls[0]["messages"][0]["role"] == "system"
    assert llama.chat_calls[0]["max_tokens"] == 256


async def test_cancel_stream_para_a_thread(model_path):
    llama = FakeLlama()
    liberar = threading.Event()

    def chunks():
        yield _chunk("um ")
        liberar.wait(2)
        yield _chunk("dois")

    llama.stream_chunks = chunks()
    client = _client(model_path, llama)
    stream = client.send_parts_stream(["oi"])

    assert await stream.__anext__() == "um "
    client.cancel_stream()
    liberar.set()
    await stream.aclose()

    assert client._cancel_event is None


async def test_resetar_sessao_limpa_o_historico(model_path):
    llama = FakeLlama()
    llama.stream_chunks = [_chunk("fim")]
    client = _client(model_path, llama)

    async for _token in client.send_parts_stream(["oi"]):
        pass
    assert client._history

    client.resetar_sessao()
    assert client._history == []


async def test_foto_offline_avisa_e_responde_ao_texto(model_path):
    llama = FakeLlama()
    llama.stream_chunks = [_chunk("resposta")]
    client = _client(model_path, llama)
    foto = CapturedImage(data=b"jpeg", width=1, height=1)

    tokens = [token async for token in client.send_parts_stream([foto, "o que é isso?"])]

    assert tokens[0] == "(Modo offline: sem Wi-Fi, respondo só ao texto da pergunta.)\n\n"
    assert "".join(tokens[1:]) == "resposta"


async def test_foto_sem_texto_pede_wifi(model_path):
    llama = FakeLlama()
    client = _client(model_path, llama)
    foto = CapturedImage(data=b"jpeg", width=1, height=1)

    tokens = [token async for token in client.send_parts_stream([foto])]

    assert len(tokens) == 1
    assert "Wi-Fi" in tokens[0] and "foto" in tokens[0].lower()
    assert llama.chat_calls == []


async def test_next_token_probs_deduplica_e_normaliza(model_path):
    llama = FakeLlama()
    llama.completion_result = {
        "choices": [
            {
                "logprobs": {
                    "top_logprobs": [
                        {
                            " azul": math.log(0.5),
                            "azul": math.log(0.2),
                            "verde": math.log(0.3),
                            "": math.log(0.1),
                        }
                    ]
                }
            }
        ]
    }
    client = _client(model_path, llama)

    probs = await client.next_token_probs("a cor do céu é", temperature=0.2, top_k=2)

    assert probs == [("azul", pytest.approx(0.7)), ("verde", pytest.approx(0.3))]
    assert sum(probability for _token, probability in probs) == pytest.approx(1.0)
    chamada = llama.completion_calls[0]
    assert chamada["max_tokens"] == 1
    assert chamada["logprobs"] == 10
    assert chamada["temperature"] == 0.2


async def test_next_token_probs_marca_continuacao_de_palavra(model_path):
    llama = FakeLlama()
    llama.completion_result = {
        "choices": [
            {
                "logprobs": {
                    "top_logprobs": [
                        {
                            "vessa": math.log(0.6),
                            "s": math.log(0.3),
                            "▁outra": math.log(0.1),
                        }
                    ]
                }
            }
        ]
    }
    client = _client(model_path, llama)

    probs = await client.next_token_probs("Era uma vez um robô que atra", top_k=3)

    assert probs == [
        (CONTINUATION_MARK + "vessa", pytest.approx(0.6)),
        (CONTINUATION_MARK + "s", pytest.approx(0.3)),
        ("outra", pytest.approx(0.1)),
    ]


async def test_next_token_probs_vazio_vira_llmerror(model_path):
    llama = FakeLlama()
    llama.completion_result = {"choices": [{"logprobs": {"top_logprobs": [{}]}}]}
    client = _client(model_path, llama)

    with pytest.raises(LLMError, match="probabilidades"):
        await client.next_token_probs("texto")


async def test_generate_with_tools_executa_e_devolve_resposta_final(model_path):
    llama = FakeLlama()
    llama.replies = [
        '<tool_call>{"name": "somar", "args": {"a": 2, "b": 3}}</tool_call>',
        "O resultado é 5.",
    ]
    client = _client(model_path, llama)
    declaracoes = [
        {
            "name": "somar",
            "description": "Soma dois números.",
            "parameters": {"type": "object", "properties": {}},
        }
    ]
    executadas = []

    def executor(name, args):
        executadas.append((name, args))
        return "5"

    texto, steps = await client.generate_with_tools("quanto é 2 + 3?", declaracoes, executor)

    assert texto == "O resultado é 5."
    assert executadas == [("somar", {"a": 2, "b": 3})]
    assert steps == [
        {"type": "tool_call", "name": "somar", "args": {"a": 2, "b": 3}},
        {"type": "tool_result", "name": "somar", "result": "5"},
    ]
    assert "somar" in llama.chat_calls[0]["messages"][0]["content"]
    assert "<tool_call>" in llama.chat_calls[0]["messages"][0]["content"]


async def test_generate_with_tools_sem_declaracoes_responde_direto(model_path):
    llama = FakeLlama()
    llama.replies = ["Resposta."]
    client = _client(model_path, llama)

    texto, steps = await client.generate_with_tools("oi", [], lambda _name, _args: "")

    assert (texto, steps) == ("Resposta.", [])
    assert len(llama.chat_calls) == 1


async def test_multiplas_tool_calls_viram_uma_unica_mensagem_user(model_path):
    llama = FakeLlama()
    llama.replies = [
        '<tool_call>{"name": "somar", "args": {"a": 2, "b": 3}}</tool_call>'
        '<tool_call>{"name": "multiplicar", "args": {"a": 4, "b": 5}}</tool_call>',
        "Pronto.",
    ]
    client = _client(model_path, llama)
    declaracoes = [
        {"name": "somar", "description": "Soma.", "parameters": {}},
        {"name": "multiplicar", "description": "Multiplica.", "parameters": {}},
    ]
    executadas = []

    def executor(name, _args):
        executadas.append(name)
        return "ok"

    texto, steps = await client.generate_with_tools("calcule", declaracoes, executor)

    assert texto == "Pronto."
    assert executadas == ["somar", "multiplicar"]
    assert [step["type"] for step in steps] == [
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
    ]
    mensagens = llama.chat_calls[1]["messages"]
    assert [message["role"] for message in mensagens] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert "Resultado de somar: ok" in mensagens[-1]["content"]
    assert "Resultado de multiplicar: ok" in mensagens[-1]["content"]


async def test_tool_call_malformada_e_limpa_sem_json_valido(model_path):
    llama = FakeLlama()
    llama.replies = ["<tool_call>Sumar</sumar>\n14 + 27 = 41"]
    client = _client(model_path, llama)
    executadas = []

    def executor(name, args):
        executadas.append((name, args))
        return ""

    texto, steps = await client.generate_with_tools(
        "quanto é 14 + 27?",
        [{"name": "calculadora", "description": "Calcula.", "parameters": {}}],
        executor,
    )

    assert texto == "14 + 27 = 41"
    assert "<tool_call" not in texto and "</" not in texto
    assert steps == []
    assert executadas == []


async def test_historico_respeita_orcamento_de_caracteres(model_path):
    llama = FakeLlama()
    llama.stream_chunks = [_chunk("12345")]
    client = LocalLLMClient(
        model_path, llama_factory=lambda **_kwargs: llama, auto_download=False, n_ctx=10
    )

    for _ in range(3):
        async for _token in client.send_parts_stream(["abcdef"]):
            pass

    total = sum(len(message["content"]) for message in client._history)
    assert total <= 20
    assert len(client._history) == 2


async def test_close_nao_trava_durante_inferencia(model_path):
    llama = FakeLlama()
    comecou = threading.Event()
    liberar = threading.Event()

    def chunks():
        comecou.set()
        liberar.wait(2)
        yield _chunk("fim")

    llama.stream_chunks = chunks()
    client = _client(model_path, llama)
    stream = client.send_parts_stream(["oi"])
    tarefa = asyncio.create_task(stream.__anext__())

    assert await asyncio.to_thread(comecou.wait, 2)
    inicio = time.monotonic()
    client.close()
    assert time.monotonic() - inicio < 0.5
    assert llama.closed == 0

    liberar.set()
    with pytest.raises(StopAsyncIteration):
        await tarefa
    assert llama.closed == 1
    assert client._llm is None


async def test_generate_image_recusa_sem_wifi(model_path):
    client = _client(model_path, FakeLlama())

    with pytest.raises(LLMError, match="Wi-Fi"):
        await client.generate_image("um gato")


async def test_modelo_ausente_avisa_para_conectar_o_wifi(tmp_path):
    client = LocalLLMClient(
        tmp_path / "nao-existe.gguf",
        llama_factory=lambda **_kwargs: FakeLlama(),
        auto_download=False,
    )

    with pytest.raises(LLMError, match="Wi-Fi"):
        async for _token in client.send_parts_stream(["oi"]):
            pass


def test_sem_llama_cpp_levanta_erro_claro(model_path):
    with patch.dict(sys.modules, {"llama_cpp": None}):
        with pytest.raises(LLMError, match="llama-cpp-python"):
            LocalLLMClient(model_path)


async def test_close_libera_o_modelo_carregado(model_path):
    llama = FakeLlama()
    llama.stream_chunks = [_chunk("ok")]
    client = _client(model_path, llama)

    async for _token in client.send_parts_stream(["oi"]):
        pass
    client.close()

    assert llama.closed == 1
    assert client._llm is None


async def test_gemma4_ativa_think_so_em_ferramentas_e_limpa_canal_thought(tmp_path):
    gemma_path = tmp_path / "gemma-4-E2B-it-Q4_0.gguf"
    gemma_path.write_bytes(b"GGUF")
    llama = FakeLlama()
    llama.stream_chunks = [_chunk("Oi!")]
    llama.replies = [
        '<|channel>thought\nPreciso somar 2 e 3.<channel|><tool_call>{"name": "somar", "arguments": {"a": 2, "b": 3}}</tool_call>',
        "<|channel>thought\nTenho o resultado.<channel|>O resultado é 5.",
    ]
    client = _client(gemma_path, llama)

    chat_tokens = [token async for token in client.send_parts_stream(["oi"])]
    assert "".join(chat_tokens) == "Oi!"
    assert not llama.chat_calls[0]["messages"][0]["content"].startswith("<|think|>")

    texto, steps = await client.generate_with_tools(
        "quanto é 2 + 3?",
        [{"name": "somar", "description": "Soma.", "parameters": {}}],
        lambda _name, _args: "5",
    )

    assert llama.chat_calls[1]["messages"][0]["content"].startswith("<|think|>\n")
    assert texto == "O resultado é 5."
    assert "<|channel>" not in texto
    assert [step["type"] for step in steps] == ["tool_call", "tool_result"]
