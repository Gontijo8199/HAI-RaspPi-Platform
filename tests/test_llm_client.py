import asyncio
import math
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@patch("google.genai.Client")
def test_init_vertex_ai_com_api_key_nao_passa_projeto(mock_genai):
    from api.llm_client import LLMClient

    LLMClient(api_key="chave", project="projeto", location="regiao")
    mock_genai.assert_called_once_with(vertexai=True, api_key="chave")


@patch("google.genai.Client")
def test_init_vertex_ai_sem_api_key_passa_projeto_e_local(mock_genai):
    from api.llm_client import LLMClient

    LLMClient(api_key="", project="projeto", location="regiao")
    mock_genai.assert_called_once_with(vertexai=True, project="projeto", location="regiao")


@patch("google.genai.Client")
def test_init_sem_vertex_ai_usa_api_key(mock_genai):
    from api.llm_client import LLMClient

    LLMClient(api_key="chave", vertexai=False)
    mock_genai.assert_called_once_with(api_key="chave")


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_send_parts_stream_produz_tokens(mock_genai):
    chunks = [MagicMock(text=t) for t in ["Olá, ", "como ", "posso ", "ajudar?"]]
    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = iter(chunks)
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    tokens = []
    async for token in client.send_parts_stream(["oi"]):
        tokens.append(token)

    assert tokens == ["Olá, ", "como ", "posso ", "ajudar?"]


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_send_parts_stream_ignora_chunks_vazios(mock_genai):
    chunks = [
        MagicMock(text="Bom dia"),
        MagicMock(text=None),
        MagicMock(text=""),
        MagicMock(text="!"),
    ]
    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = iter(chunks)
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    tokens = []
    async for token in client.send_parts_stream(["oi"]):
        tokens.append(token)

    assert tokens == ["Bom dia", "!"]


@patch("google.genai.Client")
def test_resetar_sessao_cria_novo_chat(mock_genai):
    chat1 = MagicMock()
    chat2 = MagicMock()
    mock_genai.return_value.chats.create.side_effect = [chat1, chat2]

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    assert client._chat is chat1

    client.resetar_sessao()
    assert client._chat is chat2
    assert mock_genai.return_value.chats.create.call_count == 2


# ---------- Cancelamento do stream ----------


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_fechar_o_gerador_limpa_o_evento_de_cancelamento(mock_genai):
    """Consumir parcialmente o stream e fechá-lo deve sinalizar a thread de rede parar."""
    chunks = [MagicMock(text=t) for t in ["um ", "dois ", "três"]]
    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = iter(chunks)
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    agen = client.send_parts_stream(["oi"])

    primeiro = await agen.__anext__()
    assert primeiro == "um "
    assert client._cancel_event is not None  # stream em andamento

    await agen.aclose()

    assert client._cancel_event is None


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_stream_completo_limpa_o_estado_de_cancelamento(mock_genai):
    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = iter([MagicMock(text="fim")])
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    async for _token in client.send_parts_stream(["oi"]):
        pass

    assert client._cancel_event is None


@patch("google.genai.Client")
def test_cancel_stream_sem_stream_ativa_e_noop(mock_genai):
    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    client.cancel_stream()  # não lança


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_cancel_stream_sinaliza_a_thread(mock_genai):
    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = iter([MagicMock(text="a"), MagicMock(text="b")])

    mock_chat.send_message_stream.return_value = iter([MagicMock(text="a"), MagicMock(text="b")])
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    tokens = []
    async for token in client.send_parts_stream(["oi"]):
        tokens.append(token)
        if len(tokens) == 1:
            client.cancel_stream()  # sinaliza sem lançar
            break

    assert tokens == ["a"]


# ---------- Imagens (foto da webcam) ----------


def _imagem():
    from vision.image import CapturedImage

    return CapturedImage(data=b"\xff\xd8fake", width=10, height=10)


@patch("google.genai.Client")
def test_system_prompt_orienta_o_uso_de_imagens(mock_genai):
    from api.llm_client import LLMClient

    assert "Imagens:" in LLMClient.SYSTEM_PROMPT
    assert "pessoas" in LLMClient.SYSTEM_PROMPT


# ---------- Mensagem composta (texto e fotos intercalados) ----------


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_send_parts_stream_preserva_a_ordem_numa_unica_requisicao(mock_genai):
    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = iter([MagicMock(text="ok")])
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient
    from vision.image import CapturedImage

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    foto_a = CapturedImage(data=b"A", width=1, height=1)
    foto_b = CapturedImage(data=b"B", width=1, height=1)
    tokens = [t async for t in client.send_parts_stream(["compare", foto_a, "com", foto_b, "  "])]

    assert tokens == ["ok"]
    mock_chat.send_message_stream.assert_called_once()
    (conteudo,) = mock_chat.send_message_stream.call_args.args
    assert "Mensagem do aluno" in conteudo[0]
    assert conteudo[1] == "compare"
    assert conteudo[2].inline_data.data == b"A"
    assert conteudo[3] == "com"
    assert conteudo[4].inline_data.data == b"B"
    assert "2 fotos" in conteudo[5]  # texto vazio foi descartado
    assert len(conteudo) == 6


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_erro_de_rede_vira_llm_error_legivel(mock_genai):
    import httpx

    mock_chat = MagicMock()
    mock_chat.send_message_stream.side_effect = httpx.ConnectError("dns falhou")
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient, LLMError

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    with pytest.raises(LLMError, match="conexão"):
        async for _ in client.send_parts_stream(["oi"]):
            pass
    assert client._cancel_event is None


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_erro_no_meio_do_stream_entrega_tokens_e_depois_falha(mock_genai):
    def chunks():
        yield MagicMock(text="parcial")
        raise RuntimeError("caiu")

    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = chunks()
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient, LLMError

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    recebidos = []
    with pytest.raises(LLMError):
        async for token in client.send_parts_stream(["oi"]):
            recebidos.append(token)
    assert recebidos == ["parcial"]


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_timeout_vira_llm_error(mock_genai):
    import threading

    liberar = threading.Event()

    def lento():
        liberar.wait(2)
        yield MagicMock(text="tarde demais")

    mock_chat = MagicMock()
    mock_chat.send_message_stream.return_value = lento()
    mock_genai.return_value.chats.create.return_value = mock_chat

    from api.llm_client import LLMClient, LLMError

    client = LLMClient(api_key="fake-key", model="gemma-fake", timeout=0.05)
    try:
        with pytest.raises(LLMError, match="demorou"):
            async for _ in client.send_parts_stream(["oi"]):
                pass
    finally:
        liberar.set()


def test_describe_error_traduz_erros_da_api():
    from google.genai import errors

    from api.llm_client import describe_error

    def api_error(code, message="x"):
        return errors.APIError(code, {"error": {"code": code, "message": message}})

    mensagem = describe_error(api_error(401))
    assert "chave" in mensagem and ".env" in mensagem and "secrets.toml" in mensagem
    assert "chave" in describe_error(api_error(400, "API key not valid"))
    assert "Limite" in describe_error(api_error(429))
    assert "problemas" in describe_error(api_error(503))
    assert describe_error(ValueError("??"))  # sempre devolve algo legível


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_resetar_sessao_durante_o_stream_nao_mistura_conversas(mock_genai):
    antigo, novo = MagicMock(), MagicMock()
    antigo.send_message_stream.return_value = iter([MagicMock(text="a"), MagicMock(text="b")])
    mock_genai.return_value.chats.create.side_effect = [antigo, novo]

    from api.llm_client import LLMClient

    client = LLMClient(api_key="fake-key", model="gemma-fake")
    stream = client.send_parts_stream(["oi"])
    primeiro = await stream.__anext__()
    client.resetar_sessao()  # "Nova conversa" no meio da resposta
    assert [primeiro] + [t async for t in stream] == ["a", "b"]
    novo.send_message_stream.assert_not_called()


def _image_response(*parts):
    from google.genai import types

    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(parts=list(parts)))]
    )


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_generate_image_devolve_os_bytes(mock_genai):
    from unittest.mock import AsyncMock

    from google.genai import types

    from api.llm_client import LLMClient

    generate = AsyncMock(
        return_value=_image_response(
            types.Part(text="Aqui está"),
            types.Part(inline_data=types.Blob(data=b"png", mime_type="image/png")),
        )
    )
    mock_genai.return_value.aio.models.generate_content = generate
    client = LLMClient(api_key="k", image_model="imagem-x")
    assert await client.generate_image("gato") == b"png"
    assert generate.call_args.kwargs["model"] == "imagem-x"


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_generate_image_sem_imagem_ou_com_erro_vira_llmerror(mock_genai):
    from unittest.mock import AsyncMock

    from google.genai import types

    from api.llm_client import LLMClient, LLMError

    models = mock_genai.return_value.aio.models
    client = LLMClient(api_key="k")
    models.generate_content = AsyncMock(return_value=_image_response(types.Part(text="não")))
    with pytest.raises(LLMError, match="não devolveu"):
        await client.generate_image("gato")
    models.generate_content = AsyncMock(side_effect=OSError("rede"))
    with pytest.raises(LLMError, match="Sem conexão"):
        await client.generate_image("gato")


def test_creditos_esgotados_tem_mensagem_propria():
    from google.genai import errors

    from api.llm_client import describe_error

    exc = errors.ClientError(402, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "x"}})
    mensagem = describe_error(exc)
    assert "créditos" in mensagem and "Vertex AI" in mensagem


# ---------- Próxima palavra (logprobs) ----------


def _logprobs_response(*pairs, chosen=()):
    from google.genai import types

    candidates = [
        types.LogprobsResultCandidate(token=token, log_probability=math.log(probability))
        for token, probability in pairs
    ]
    chosen_candidates = [
        types.LogprobsResultCandidate(token=token, log_probability=math.log(probability))
        for token, probability in chosen
    ]
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                logprobs_result=types.LogprobsResult(
                    top_candidates=[types.LogprobsResultTopCandidates(candidates=candidates)],
                    chosen_candidates=chosen_candidates or None,
                )
            )
        ]
    )


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_normaliza_e_usa_o_modelo_rapido(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        return_value=_logprobs_response((" soma", 0.8), (" resultado", 0.2), ("", 0.5))
    )
    client = LLMClient(api_key="k", fast_model="rapido")

    probs = await client.next_token_probs("2 + 2 =", temperature=0.2, top_k=2)

    assert probs == [("soma", pytest.approx(0.8)), ("resultado", pytest.approx(0.2))]
    kwargs = models.generate_content.call_args.kwargs
    assert kwargs["model"] == "rapido"
    config = kwargs["config"]
    assert config.response_logprobs is True
    assert config.logprobs == 2
    assert config.max_output_tokens == 6
    assert config.temperature == 0.2
    assert config.thinking_config.thinking_budget == 0


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_deduplica_tokens_iguais_e_normaliza(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        return_value=_logprobs_response(
            (" azul", 0.5), ("azul", 0.2), ("verde", 0.3), ("amarelo", 0.1)
        )
    )
    client = LLMClient(api_key="k")

    probs = await client.next_token_probs("a cor do céu é", top_k=2)

    assert probs == [("azul", pytest.approx(0.7)), ("verde", pytest.approx(0.3))]
    assert sum(probability for _token, probability in probs) == pytest.approx(1.0)


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_junta_subtokens_da_palavra_escolhida(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        return_value=_logprobs_response(
            (" atra", 0.5),
            (" passa", 0.3),
            (" corre", 0.2),
            chosen=(("atra", 0.5), ("vessa", 0.4)),
        )
    )
    client = LLMClient(api_key="k")

    probs = await client.next_token_probs("um robô que", top_k=3)

    assert probs == [
        ("atravessa", pytest.approx(0.5)),
        ("passa", pytest.approx(0.3)),
        ("corre", pytest.approx(0.2)),
    ]
    assert sum(probability for _token, probability in probs) == pytest.approx(1.0)


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_junta_continuacao_sem_espaco(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        return_value=_logprobs_response(
            (" po", 0.6),
            (" ca", 0.4),
            chosen=(("po", 0.6), ("ção", 0.5)),
        )
    )
    client = LLMClient(api_key="k")

    probs = await client.next_token_probs("a feiticeira fez a", top_k=2)

    assert probs == [("poção", pytest.approx(0.6)), ("ca", pytest.approx(0.4))]


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_nao_junta_subtoken_com_espaco(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        return_value=_logprobs_response(
            (" atra", 0.7),
            (" passa", 0.3),
            chosen=(("atra", 0.7), (" vessa", 0.2)),
        )
    )
    client = LLMClient(api_key="k")

    probs = await client.next_token_probs("um robô que", top_k=2)

    assert probs == [("atra", pytest.approx(0.7)), ("passa", pytest.approx(0.3))]


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_timeout_vira_llmerror(mock_genai):
    from api.llm_client import LLMClient, LLMError

    async def lento(**_kwargs):
        await asyncio.Event().wait()

    models = mock_genai.return_value.aio.models
    models.generate_content = lento
    client = LLMClient(api_key="k", timeout=0.01)

    with pytest.raises(LLMError, match="demorou"):
        await client.next_token_probs("texto")


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_sem_candidatos_vira_llmerror(mock_genai):
    from google.genai import types

    from api.llm_client import LLMClient, LLMError

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(return_value=types.GenerateContentResponse(candidates=[]))
    client = LLMClient(api_key="k")

    with pytest.raises(LLMError, match="probabilidades"):
        await client.next_token_probs("texto")


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_next_token_probs_com_erro_de_rede_vira_llmerror(mock_genai):
    from api.llm_client import LLMClient, LLMError

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(side_effect=OSError("rede"))
    client = LLMClient(api_key="k")

    with pytest.raises(LLMError, match="Sem conexão"):
        await client.next_token_probs("texto")


# ---------- Ferramentas ----------


def _tool_call_response(name, args):
    from google.genai import types

    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(
                    role="model",
                    parts=[types.Part(function_call=types.FunctionCall(name=name, args=args))],
                )
            )
        ]
    )


def _text_response(text):
    from google.genai import types

    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(content=types.Content(role="model", parts=[types.Part(text=text)]))
        ]
    )


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_generate_with_tools_executa_e_devolve_o_texto_final(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        side_effect=[
            _tool_call_response("somar", {"a": 2, "b": 3}),
            _text_response("O resultado é 5."),
        ]
    )
    declarations = [
        {
            "name": "somar",
            "description": "Soma dois números.",
            "parameters": {
                "type": "object",
                "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
            },
        }
    ]
    executadas = []

    def executor(name, args):
        executadas.append((name, args))
        return "5"

    client = LLMClient(api_key="k", model="modelo-x")
    texto, steps = await client.generate_with_tools(
        "quanto é 2 + 3?", declarations, executor, system_instruction="Use as ferramentas."
    )

    assert texto == "O resultado é 5."
    assert executadas == [("somar", {"a": 2, "b": 3})]
    assert steps == [
        {"type": "tool_call", "name": "somar", "args": {"a": 2, "b": 3}},
        {"type": "tool_result", "name": "somar", "result": "5"},
    ]
    primeira = models.generate_content.call_args_list[0].kwargs
    assert primeira["model"] == "modelo-x"
    assert primeira["config"].system_instruction == "Use as ferramentas."
    assert primeira["config"].thinking_config is None
    declaracao = primeira["config"].tools[0].function_declarations[0]
    assert declaracao.name == "somar"
    assert declaracao.description == "Soma dois números."
    segunda = models.generate_content.call_args_list[1].kwargs
    resposta = segunda["contents"][-1].parts[0].function_response
    assert resposta.name == "somar"
    assert resposta.response == {"result": "5"}


def _tool_calls_response(*calls):
    from google.genai import types

    parts = [
        types.Part(function_call=types.FunctionCall(name=name, args=args)) for name, args in calls
    ]
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=parts))]
    )


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_generate_with_tools_agrupa_chamadas_paralelas_num_unico_turno(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(
        side_effect=[
            _tool_calls_response(("somar", {"a": 2, "b": 3}), ("multiplicar", {"a": 2, "b": 3})),
            _text_response("Pronto."),
        ]
    )

    def executor(_name, _args):
        return "6"

    client = LLMClient(api_key="k")
    texto, steps = await client.generate_with_tools("calcule", [], executor)

    assert texto == "Pronto."
    assert steps == [
        {"type": "tool_call", "name": "somar", "args": {"a": 2, "b": 3}},
        {"type": "tool_result", "name": "somar", "result": "6"},
        {"type": "tool_call", "name": "multiplicar", "args": {"a": 2, "b": 3}},
        {"type": "tool_result", "name": "multiplicar", "result": "6"},
    ]
    contents = models.generate_content.call_args_list[1].kwargs["contents"]
    ultimo = contents[-1]
    assert ultimo.role == "user"
    assert [part.function_response.name for part in ultimo.parts] == ["somar", "multiplicar"]
    assert [part.function_response.response for part in ultimo.parts] == [
        {"result": "6"},
        {"result": "6"},
    ]
    assert contents[-2].role == "model"
    assert len([content for content in contents if content.role == "user"]) == 2


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_generate_with_tools_sem_declaracoes_nao_envia_ferramentas(mock_genai):
    from api.llm_client import LLMClient

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(return_value=_text_response("Pronto."))
    client = LLMClient(api_key="k")

    texto, steps = await client.generate_with_tools("oi", [], lambda _name, _args: "")
    assert (texto, steps) == ("Pronto.", [])
    assert models.generate_content.call_args.kwargs["config"].tools is None


@patch("google.genai.Client")
@pytest.mark.asyncio
async def test_generate_with_tools_com_erro_vira_llmerror(mock_genai):
    from api.llm_client import LLMClient, LLMError

    models = mock_genai.return_value.aio.models
    models.generate_content = AsyncMock(side_effect=OSError("rede"))
    client = LLMClient(api_key="k")

    with pytest.raises(LLMError, match="Sem conexão"):
        await client.generate_with_tools("oi", [], lambda _name, _args: "")
