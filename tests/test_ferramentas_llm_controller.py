"""Controller do módulo IA com Ferramentas com um LLM de mentira."""

import asyncio

from fakes import FakeLLM

from api.llm_client import LLMError
from modules.ferramentas_llm.controller import ToolsLabController


def make(llm=None):
    tasks = []

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = ToolsLabController("IA com Ferramentas", lambda: None, llm or FakeLLM(), spawn)
    return controller, tasks


async def run(tasks):
    await asyncio.gather(*tasks)
    tasks.clear()


def test_selecionar_missoes_atualiza_o_texto():
    controller, _ = make()

    assert controller.missionIndex == 0
    assert "Feira de Ciências" in controller.missionQuestion

    controller.selectMission(1)
    assert controller.missionIndex == 1
    assert "Combo Espacial" in controller.missionQuestion
    assert "Calculadora" in controller.missionRequiredHint

    controller.selectMission(9)
    assert controller.missionIndex == 1
    controller.close()


def test_alternar_ferramentas():
    controller, _ = make()

    assert not controller.toolDocs
    assert not controller.toolCalc
    assert not controller.toolAgenda

    controller.toggleTool("docs")
    assert controller.toolDocs
    controller.toggleTool("docs")
    assert not controller.toolDocs

    controller.toggleTool("calcular")
    assert controller.toolCalc
    controller.toggleTool("agenda")
    assert controller.toolAgenda

    controller.toggleTool("inexistente")
    assert controller.toolCalc and controller.toolAgenda
    controller.close()


async def test_pergunta_sem_ferramentas_alucina():
    llm = FakeLLM(tools_result=("A feira é sobre animais.", []))
    controller, tasks = make(llm)

    controller.ask()
    assert controller.busy
    await run(tasks)

    assert not controller.busy
    assert controller.hasResult
    assert not controller.answerCorrect
    assert controller.verdict.startswith("⚠")
    assert controller.steps.rowCount() == 0
    assert llm.tool_requests[0][1] == []
    assert "alucinou" in controller.lesson
    controller.close()


async def test_pergunta_com_ferramentas_acerta_e_mostra_passos():
    steps = [
        {"type": "tool_call", "name": "buscar_documentos", "args": {"termo": "feira"}},
        {
            "type": "tool_result",
            "name": "buscar_documentos",
            "result": "Tema: Planetas e Robôs. Sala 204.",
        },
    ]
    llm = FakeLLM(tools_result=("O tema é Planetas e Robôs, na Sala 204.", steps))
    controller, tasks = make(llm)

    controller.toggleTool("docs")
    controller.ask()
    await run(tasks)

    assert controller.answerCorrect
    assert controller.verdict == "✓ Resposta correta!"
    assert controller.steps.rowCount() == 1
    row = controller.steps.rows[0]
    assert row["title"] == '🔧 buscar_documentos("feira")'
    assert row["detail"] == "→ Tema: Planetas e Robôs. Sala 204."
    assert [item["name"] for item in llm.tool_requests[0][1]] == ["buscar_documentos"]
    assert llm.tool_requests[0][2]
    controller.close()


async def test_missao_2_usa_documentos_e_calculadora():
    steps = [
        {"type": "tool_call", "name": "buscar_documentos", "args": {"termo": "combo"}},
        {"type": "tool_result", "name": "buscar_documentos", "result": "R$ 13,50"},
        {"type": "tool_call", "name": "calcular", "args": {"expressao": "14 * 13.5"}},
        {"type": "tool_result", "name": "calcular", "result": "189"},
    ]
    llm = FakeLLM(tools_result=("O total é R$ 189,00.", steps))
    controller, tasks = make(llm)

    controller.selectMission(1)
    controller.toggleTool("docs")
    controller.toggleTool("calc")
    controller.ask()
    await run(tasks)

    assert controller.answerCorrect
    assert [item["name"] for item in llm.tool_requests[0][1]] == [
        "buscar_documentos",
        "calcular",
    ]
    assert controller.steps.rowCount() == 2
    controller.close()


async def test_argumentos_gigantes_sao_truncados_nos_passos():
    long_arg = "x" * 120
    steps = [
        {"type": "tool_call", "name": "buscar_documentos", "args": {"termo": long_arg}},
        {"type": "tool_result", "name": "buscar_documentos", "result": "nada"},
    ]
    llm = FakeLLM(tools_result=("Sem resultado.", steps))
    controller, tasks = make(llm)

    controller.toggleTool("docs")
    controller.ask()
    await run(tasks)

    title = controller.steps.rows[0]["title"]
    assert "…" in title
    assert long_arg not in title
    controller.close()


async def test_erro_do_llm_vira_aviso():
    controller, tasks = make(FakeLLM(error=LLMError("Limite de uso da IA atingido.")))

    controller.ask()
    await run(tasks)

    assert controller.error
    assert "Limite" in controller.status
    assert not controller.busy
    assert not controller.hasResult
    controller.close()


async def test_depois_de_fechar_ignora_acoes():
    controller, tasks = make()

    controller.close()
    controller.selectMission(2)
    controller.toggleTool("docs")
    controller.ask()

    assert tasks == []
    assert controller.missionIndex == 0
    assert not controller.toolDocs
    assert not controller.hasResult


class GatedLLM:
    def __init__(self):
        self.gate = asyncio.Event()
        self.called = False

    async def generate_with_tools(self, *_args, **_kwargs):
        self.called = True
        await self.gate.wait()
        return "Planetas e Robôs na Sala 204", []


async def test_resultado_que_chega_depois_de_fechar_e_ignorado():
    llm = GatedLLM()
    controller, tasks = make(llm)

    controller.ask()
    controller.ask()
    assert len(tasks) == 1
    await asyncio.sleep(0)
    controller.close()
    llm.gate.set()
    await run(tasks)

    assert llm.called
    assert not controller.hasResult
    assert controller.answer == ""
