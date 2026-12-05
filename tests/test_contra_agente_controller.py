"""Controller do módulo "Você contra a IA" com um LLM de mentira."""

import asyncio

from fakes import FakeLLM

from api.llm_client import LLMError
from modules.contra_agente.controller import VsAgentController
from modules.contra_agente.logic import AGENT_TOOL_DECLARATIONS, CHALLENGES

_AGENT_STEPS = [
    {"type": "tool_call", "name": "buscar_pistas", "args": {"consulta": "Z-9"}},
    {"type": "tool_result", "name": "buscar_pistas", "result": "Ficha do Robô Z-9: Sala 3."},
    {"type": "tool_call", "name": "calcular", "args": {"expressao": "60 - 35"}},
    {"type": "tool_result", "name": "calcular", "result": "25"},
]


def make(llm):
    tasks = []
    calls = []

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = VsAgentController("Você contra a IA", lambda: calls.append(1), llm, spawn)
    return controller, tasks, calls


class GatedLLM(FakeLLM):
    def __init__(self, gate):
        super().__init__(tools_result=("Sala 3 e 25 minutos.", []))
        self.gate = gate

    async def generate_with_tools(self, *args, **kwargs):
        await self.gate.wait()
        return self.tools_result


async def test_jogo_passo_a_passo_e_comparacao_lado_a_lado():
    llm = FakeLLM(tools_result=("O Robô Z-9 está na Sala 3 e faltam 25 minutos.", _AGENT_STEPS))
    c, tasks, _ = make(llm)
    assert c.title == "Você contra a IA"
    assert c.phase == "play" and c.challengeIndex == 0
    assert c.challengeTitle == CHALLENGES[0].title
    assert c.selectedTool == "buscar_pistas"
    assert c.toolPlaceholder == "Ex.: Z-9"

    c.callUserTool("   ")
    assert c.error and c.userToolCount == 0 and c.userSteps.rows == []

    c.callUserTool("Z-9")
    c.selectTool("calcular")
    assert c.selectedTool == "calcular"
    assert c.quickQueries == CHALLENGES[0].quick_queries["calcular"]
    assert c.toolPlaceholder == "Ex.: 60 - 35"
    c.callUserTool("60 - 35")
    assert c.userToolCount == 2
    assert c.userSteps.rows[0]["line"] == '🔧 buscar_pistas("Z-9")'
    assert c.userSteps.rows[-1]["line"] == "→ 25"

    c.submitAnswer("  O robô está na Sala 3 e faltam 25 minutos. ")
    assert c.busy and len(tasks) == 1
    c.submitAnswer("outra resposta")
    assert len(tasks) == 1
    await asyncio.gather(*tasks)

    assert not c.busy and c.phase == "compare"
    assert c.userAnswer == "O robô está na Sala 3 e faltam 25 minutos."
    assert c.agentAnswer == "O Robô Z-9 está na Sala 3 e faltam 25 minutos."
    assert c.userCorrect and c.agentCorrect
    assert c.userToolCount == 2 and c.agentToolCount == 2
    assert len(c.agentSteps.rows) == 4
    assert c.comparisonSummary.startswith("Os dois acertaram")
    assert "Você usou 2 ferramentas;" in c.comparisonSummary
    prompt, declarations, instruction, max_steps = llm.tool_requests[0]
    assert prompt == CHALLENGES[0].prompt
    assert declarations is AGENT_TOOL_DECLARATIONS
    assert "português" in instruction and max_steps == 6
    c.close()


async def test_resposta_vazia_e_recusada():
    llm = FakeLLM()
    c, tasks, _ = make(llm)
    c.submitAnswer("   ")
    assert c.error and not c.busy
    assert tasks == [] and llm.tool_requests == []
    c.close()


async def test_erro_do_llm_vira_aviso_e_volta_para_o_jogo():
    c, tasks, _ = make(FakeLLM(error=LLMError("Limite de uso da IA atingido.")))
    c.submitAnswer("Sala 3 e 25 minutos")
    await asyncio.gather(*tasks)
    assert c.error and "Limite" in c.status
    assert not c.busy and c.phase == "play"
    assert c.userAnswer == "" and c.agentSteps.rows == []
    c.close()


async def test_agente_acerta_quando_o_aluno_erra():
    c, tasks, _ = make(FakeLLM(tools_result=("Sala 3 e 25 minutos.", [])))
    c.submitAnswer("Acho que é a Sala 1.")
    await asyncio.gather(*tasks)
    assert not c.userCorrect and c.agentCorrect
    assert c.agentToolCount == 0
    assert "O Agente acertou e você errou" in c.comparisonSummary
    c.close()


async def test_troca_de_missao_reinicia_os_passos():
    c, _, _ = make(FakeLLM())
    c.callUserTool("Z-9")
    c.selectChallenge(1)
    assert c.challengeIndex == 1 and c.challengeTitle == CHALLENGES[1].title
    assert c.userSteps.rows == [] and c.userToolCount == 0
    c.selectChallenge(9)
    c.selectChallenge(-1)
    assert c.challengeIndex == 1
    c.selectTool("calcular")
    c.callUserTool("2 + 2")
    assert c.userSteps.rows[-1]["line"] == "→ 4"
    c.close()


async def test_nova_missao_avanca_e_limpa_a_comparacao():
    c, tasks, _ = make(FakeLLM(tools_result=("Sala 3 e 25 minutos.", [])))
    c.callUserTool("Z-9")
    c.submitAnswer("Sala 3 e 25 minutos")
    await asyncio.gather(*tasks)
    assert c.phase == "compare" and c.userSteps.rows
    assert "Você usou 1 ferramenta;" in c.comparisonSummary
    c.playAgain()
    assert c.phase == "play" and c.challengeIndex == 1
    assert c.userSteps.rows == [] and c.agentSteps.rows == []
    assert c.userAnswer == "" and c.agentAnswer == ""
    assert c.comparisonSummary == ""
    assert not c.userCorrect and not c.agentCorrect
    c.close()


async def test_chamadas_depois_de_close_sao_ignoradas():
    c, tasks, calls = make(FakeLLM())
    c.close()
    c.callUserTool("Z-9")
    c.submitAnswer("Sala 3")
    c.selectTool("calcular")
    c.selectChallenge(2)
    c.playAgain()
    c.back()
    assert c.phase == "play" and c.challengeIndex == 0
    assert c.userSteps.rows == [] and c.agentSteps.rows == []
    assert tasks == [] and calls == []
    assert c.selectedTool == "buscar_pistas"


async def test_resultado_atrasado_depois_de_close_e_ignorado():
    gate = asyncio.Event()
    c, tasks, _ = make(GatedLLM(gate))
    c.submitAnswer("Sala 3 e 25 minutos")
    await asyncio.sleep(0)
    c.close()
    gate.set()
    await asyncio.gather(*tasks)
    assert c.phase == "play"
    assert c.userAnswer == "" and c.agentAnswer == ""
    assert c.agentSteps.rows == []
