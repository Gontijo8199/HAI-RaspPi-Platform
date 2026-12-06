"""Controller da Próxima Palavra com LLM, microfone e Whisper de mentira."""

import asyncio

import pytest
from fakes import FakeLLM, FakeServices

from api.llm_client import LLMError
from modules.proxima_palavra.controller import NextWordController
from modules.proxima_palavra.logic import PRESET_PROMPTS

CANDIDATES = [
    ("sempre", 0.5),
    ("nunca", 0.2),
    ("às", 0.15),
    ("vezes", 0.1),
    ("junto", 0.05),
]


class GateLLM(FakeLLM):
    async def next_token_probs(self, text, temperature=1.0, top_k=5):
        await self.gate.wait()
        return await super().next_token_probs(text, temperature, top_k)


def make(llm=None, services=None):
    services = services or FakeServices()
    if llm is None:
        llm = FakeLLM(token_probs=CANDIDATES)
    tasks = []

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = NextWordController("Próxima Palavra", lambda: None, llm, services, spawn)
    return controller, tasks, services, llm


def index_of(controller, token):
    return next(i for i, row in enumerate(controller.options.rows) if row["token"] == token)


async def settled(controller, tasks):
    await asyncio.gather(*tasks)
    assert not controller.busy


async def test_estado_inicial_e_presets():
    controller, _tasks, _services, _llm = make()
    assert controller.title == "Próxima Palavra"
    assert controller.mode == "quiz"
    assert controller.temperature == 1.0
    assert controller.presets == PRESET_PROMPTS
    assert controller.scoreText == "Acertos: 0 · Erros: 0 · Sequência: 0"
    assert controller.wins == 0 and controller.errors == 0 and controller.streak == 0
    assert controller.rounds == 0
    assert controller.options.rowCount() == 0
    assert not controller.busy and not controller.error and not controller.revealed
    assert controller.micEnabled is True
    await controller.close()


async def test_quiz_acerto_revela_placar_e_continua_com_a_palavra_da_ia():
    controller, tasks, _services, llm = make()
    controller.setText("Um bom amigo")
    controller.predict()
    assert controller.busy
    await settled(controller, tasks)

    assert controller.options.rowCount() == 5
    assert [row["token"] for row in controller.options.rows].count("sempre") == 1
    assert not controller.revealed
    assert all(row["isTop"] is False for row in controller.options.rows)
    assert "você acha" in controller.status
    assert len(llm.prob_requests) == 1
    assert llm.prob_requests[0][2] == 5

    top = index_of(controller, "sempre")
    controller.chooseOption(top)
    assert controller.revealed is True
    assert controller.text == "Um bom amigo"
    assert controller.feedbackKind == "success"
    assert "acertou" in controller.feedback.lower()
    assert controller.scoreText == "Acertos: 1 · Erros: 0 · Sequência: 1"
    assert controller.options.rows[top]["isTop"] is True
    assert controller.options.rows[top]["isChosen"] is True

    controller.chooseOption(index_of(controller, "nunca"))
    assert controller.scoreText == "Acertos: 1 · Erros: 0 · Sequência: 1"

    controller.continueNext()
    await settled(controller, tasks)
    assert controller.text == "Um bom amigo sempre"
    assert controller.revealed is False
    assert len(llm.prob_requests) == 2
    await controller.close()


async def test_quiz_erro_mostra_a_escolha_da_ia_e_nao_pontua():
    controller, tasks, _services, _llm = make()
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    controller.chooseOption(index_of(controller, "nunca"))
    assert controller.revealed is True
    assert controller.feedbackKind == "error"
    assert "escolheu" in controller.feedback.lower()
    assert "sempre" in controller.feedback
    assert controller.scoreText == "Acertos: 0 · Erros: 1 · Sequência: 0"
    chosen = controller.options.rows[index_of(controller, "nunca")]
    assert chosen["isChosen"] is True and chosen["isTop"] is False
    await controller.close()


async def test_explorar_recalcula_temperatura_sem_nova_chamada():
    controller, tasks, _services, llm = make()
    controller.setMode("explore")
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    calls = len(llm.prob_requests)
    base = next(row["prob"] for row in controller.options.rows if row["token"] == "sempre")

    controller.setTemperature(0.3)
    low = next(row["prob"] for row in controller.options.rows if row["token"] == "sempre")
    assert low > base
    assert sum(row["prob"] for row in controller.options.rows) == pytest.approx(1.0)

    controller.setTemperature(1.8)
    high = next(row["prob"] for row in controller.options.rows if row["token"] == "sempre")
    assert high < base

    assert len(llm.prob_requests) == calls
    assert controller.temperature == 1.8
    assert controller.revealed is False
    assert sum(row["isTop"] for row in controller.options.rows) == 1
    assert controller.feedback == ""
    await controller.close()


async def test_explorar_tocar_na_palavra_adiciona_e_preve_de_novo():
    controller, tasks, _services, llm = make()
    controller.setMode("explore")
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    calls = len(llm.prob_requests)
    chosen = index_of(controller, "nunca")
    controller.chooseOption(chosen)
    await settled(controller, tasks)

    assert controller.text == "Um bom amigo nunca"
    assert len(llm.prob_requests) == calls + 1
    assert controller.options.rowCount() == 5
    await controller.close()


async def test_temperatura_e_limitada_aos_extremos():
    controller, _tasks, _services, _llm = make()
    controller.setTemperature(9)
    assert controller.temperature == 2.5
    controller.setTemperature(-1)
    assert controller.temperature == 0.1
    await controller.close()


async def test_quiz_nunca_avanca_com_o_palpite_do_aluno():
    controller, tasks, _services, llm = make()
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    controller.playWord(index_of(controller, "nunca"))
    assert controller.busy is False
    assert controller.revealed is True
    assert controller.text == "Um bom amigo"
    assert controller.feedbackKind == "error"
    assert controller.scoreText == "Acertos: 0 · Erros: 1 · Sequência: 0"
    assert len(llm.prob_requests) == 1

    controller.continueNext()
    await settled(controller, tasks)
    assert controller.text == "Um bom amigo sempre"
    assert len(llm.prob_requests) == 2
    await controller.close()


async def test_quiz_sequencia_sobe_acertos_e_zera_no_erro():
    controller, tasks, _services, _llm = make()
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    controller.chooseOption(index_of(controller, "sempre"))
    assert (controller.wins, controller.errors, controller.streak) == (1, 0, 1)

    controller.continueNext()
    await settled(controller, tasks)
    controller.chooseOption(index_of(controller, "sempre"))
    assert (controller.wins, controller.errors, controller.streak) == (2, 0, 2)

    controller.continueNext()
    await settled(controller, tasks)
    controller.chooseOption(index_of(controller, "nunca"))
    assert (controller.wins, controller.errors, controller.streak) == (2, 1, 0)
    assert controller.scoreText == "Acertos: 2 · Erros: 1 · Sequência: 0"
    await controller.close()


async def test_criatividade_muda_as_porcentagens_sem_nova_chamada():
    controller, tasks, _services, llm = make()
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    calls = len(llm.prob_requests)
    base = next(row["prob"] for row in controller.options.rows if row["token"] == "sempre")
    controller.setTemperature(0.3)
    calma = next(row["prob"] for row in controller.options.rows if row["token"] == "sempre")
    assert calma > base
    controller.setTemperature(1.6)
    criativa = next(row["prob"] for row in controller.options.rows if row["token"] == "sempre")
    assert criativa < base
    assert len(llm.prob_requests) == calls
    await controller.close()


async def test_ditado_por_voz_preenche_o_texto():
    controller, tasks, services, _llm = make()
    controller.toggleMic()
    recorder = services.recorders[0]
    assert controller.recording is True
    assert recorder.recording is True
    assert controller.micLabel == "■ Parar"

    controller.toggleMic()
    assert controller.recording is False
    await asyncio.gather(*tasks)

    assert services.asr.calls == 1
    assert controller.text == services.asr.text
    assert controller.recording is False
    await controller.close()


async def test_erro_do_llm_vira_status_sem_opcoes():
    llm = FakeLLM(error=LLMError("Sem conexão com o serviço de IA."))
    controller, tasks, _services, _llm = make(llm)
    controller.setText("Um bom amigo")
    controller.predict()
    await settled(controller, tasks)

    assert controller.error is True
    assert "Sem conexão" in controller.status
    assert controller.options.rowCount() == 0
    await controller.close()


@pytest.mark.parametrize("action", ["reset", "set_text", "pick_preset"])
async def test_editar_ou_resetar_durante_previsao_libera_busy(action):
    llm = GateLLM(token_probs=CANDIDATES)
    llm.gate = asyncio.Event()
    controller, tasks, _services, _llm = make(llm)
    controller.setText("Um bom amigo")
    controller.predict()
    await asyncio.sleep(0)
    assert controller.busy is True

    if action == "reset":
        controller.reset()
    elif action == "set_text":
        controller.setText("Outra frase")
    else:
        controller.pickPreset(PRESET_PROMPTS[0])

    assert controller.busy is False
    assert controller.options.rowCount() == 0

    if action == "reset":
        controller.setText("Nova frase")
    controller.predict()
    assert controller.busy is True

    llm.gate.set()
    await asyncio.gather(*tasks)
    assert controller.busy is False
    assert controller.options.rowCount() == 5
    await controller.close()


async def test_resultado_atrasado_apos_close_e_ignorado():
    llm = GateLLM(token_probs=CANDIDATES)
    llm.gate = asyncio.Event()
    controller, tasks, _services, _llm = make(llm)
    controller.setText("Um bom amigo")
    controller.predict()
    await asyncio.sleep(0)
    assert controller.busy is True

    await controller.close()
    llm.gate.set()
    await asyncio.gather(*tasks)

    assert controller.options.rowCount() == 0
    assert controller.revealed is False
    assert controller.feedback == ""


async def test_predizer_sem_texto_e_entradas_apos_fechar_sao_ignoradas():
    controller, tasks, _services, llm = make()
    controller.predict()
    assert controller.error is True
    assert "Escreva" in controller.status
    assert tasks == [] and llm.prob_requests == []

    calls = []
    controller._go_back = lambda: calls.append(1)
    controller.back()
    assert calls == [1]

    await controller.close()
    controller.setText("depois")
    controller.predict()
    controller.chooseOption(0)
    controller.continueNext()
    controller.reset()
    controller.toggleMic()
    controller.back()
    assert controller.text == ""
    assert calls == [1]
