"""
Estado e ações da tela "Você contra a IA".

O aluno investiga com as mesmas ferramentas que o Agente de IA e, ao enviar a
resposta, o agente resolve a mesma missão; a tela então mostra os dois caminhos
lado a lado. A comparação é assíncrona e é descartada se o módulo fechar.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine

from PySide6.QtCore import Property, QObject, Signal, Slot

from api.llm_client import LLMError
from modules.contra_agente.logic import (
    AGENT_TOOL_DECLARATIONS,
    CHALLENGES,
    check_solution,
    format_step_list,
    run_challenge_tool,
)
from ui.models import ListModel

_SYSTEM_INSTRUCTION = (
    "Você é um agente de investigação escolar. Use as ferramentas disponíveis antes de "
    "responder, uma chamada por vez, com argumentos curtos. No final, responda em uma "
    "frase, em português brasileiro, com os nomes e números que encontrou."
)

_TOOL_NAMES = {item["name"] for item in AGENT_TOOL_DECLARATIONS}
_GENERIC_PLACEHOLDER = "Digite o que deseja buscar ou calcular"


class VsAgentController(QObject):
    changed = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        llm,
        spawn: Callable[[Coroutine], None],
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._llm = llm
        self._spawn = spawn
        self._index = 0
        self._phase = "play"
        self._selected_tool = AGENT_TOOL_DECLARATIONS[0]["name"]
        self._busy = False
        self._status = ""
        self._error = False
        self._user_steps = ListModel(["kind", "line"], self)
        self._agent_steps = ListModel(["kind", "line"], self)
        self._user_answer = ""
        self._agent_answer = ""
        self._user_correct = False
        self._agent_correct = False
        self._comparison_summary = ""
        self._closed = False

    def _get_title(self) -> str:
        return self._title

    def _get_phase(self) -> str:
        return self._phase

    def _get_challenge_index(self) -> int:
        return self._index

    def _get_challenge_title(self) -> str:
        return self._challenge.title

    def _get_challenge_prompt(self) -> str:
        return self._challenge.prompt

    def _get_selected_tool(self) -> str:
        return self._selected_tool

    def _get_tool_placeholder(self) -> str:
        suggestions = self._challenge.quick_queries.get(self._selected_tool, [])
        return f"Ex.: {suggestions[0]}" if suggestions else _GENERIC_PLACEHOLDER

    def _get_quick_queries(self) -> list[str]:
        return list(self._challenge.quick_queries.get(self._selected_tool, []))

    def _get_busy(self) -> bool:
        return self._busy

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_user_steps(self) -> ListModel:
        return self._user_steps

    def _get_agent_steps(self) -> ListModel:
        return self._agent_steps

    def _get_user_answer(self) -> str:
        return self._user_answer

    def _get_agent_answer(self) -> str:
        return self._agent_answer

    def _get_user_correct(self) -> bool:
        return self._user_correct

    def _get_agent_correct(self) -> bool:
        return self._agent_correct

    def _get_user_tool_count(self) -> int:
        return sum(1 for row in self._user_steps.rows if row["kind"] == "call")

    def _get_agent_tool_count(self) -> int:
        return sum(1 for row in self._agent_steps.rows if row["kind"] == "call")

    def _get_comparison_summary(self) -> str:
        return self._comparison_summary

    title = Property(str, _get_title, constant=True)
    phase = Property(str, _get_phase, notify=changed)
    challengeIndex = Property(int, _get_challenge_index, notify=changed)
    challengeTitle = Property(str, _get_challenge_title, notify=changed)
    challengePrompt = Property(str, _get_challenge_prompt, notify=changed)
    selectedTool = Property(str, _get_selected_tool, notify=changed)
    toolPlaceholder = Property(str, _get_tool_placeholder, notify=changed)
    quickQueries = Property("QVariantList", _get_quick_queries, notify=changed)
    busy = Property(bool, _get_busy, notify=changed)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    userSteps = Property(QObject, _get_user_steps, constant=True)
    agentSteps = Property(QObject, _get_agent_steps, constant=True)
    userAnswer = Property(str, _get_user_answer, notify=changed)
    agentAnswer = Property(str, _get_agent_answer, notify=changed)
    userCorrect = Property(bool, _get_user_correct, notify=changed)
    agentCorrect = Property(bool, _get_agent_correct, notify=changed)
    userToolCount = Property(int, _get_user_tool_count, notify=changed)
    agentToolCount = Property(int, _get_agent_tool_count, notify=changed)
    comparisonSummary = Property(str, _get_comparison_summary, notify=changed)

    @property
    def _challenge(self):
        return CHALLENGES[self._index]

    @Slot(int)
    def selectChallenge(self, index: int) -> None:
        if self._closed or self._busy or not 0 <= index < len(CHALLENGES):
            return
        self._index = index
        self._start_play()

    @Slot(str)
    def selectTool(self, name: str) -> None:
        if self._closed or self._busy or name not in _TOOL_NAMES:
            return
        self._selected_tool = name
        self.changed.emit()

    @Slot(str)
    def callUserTool(self, arg: str) -> None:
        if self._closed or self._busy or self._phase != "play":
            return
        argument = arg.strip()
        if not argument:
            self._show("Escolha uma sugestão ou escreva o argumento da ferramenta.", error=True)
            return
        call = {"type": "tool_call", "name": self._selected_tool, "args": {"arg": argument}}
        result = run_challenge_tool(self._selected_tool, {"arg": argument})
        for step in (call, {"type": "tool_result", "result": result}):
            for row in format_step_list([step]):
                self._user_steps.append(row)
        self._show("")

    @Slot(str)
    def submitAnswer(self, answer: str) -> None:
        if self._closed or self._busy or self._phase != "play":
            return
        final = answer.strip()
        if not final:
            self._show("Escreva sua resposta final antes de comparar.", error=True)
            return
        self._busy = True
        self._show("Comparando com o Agente de IA…")
        self._spawn(self._compare(final))

    @Slot()
    def playAgain(self) -> None:
        if self._closed or self._busy:
            return
        self._index = (self._index + 1) % len(CHALLENGES)
        self._start_play()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        self._closed = True

    async def _compare(self, answer: str) -> None:
        challenge = self._challenge
        try:
            final, steps = await self._llm.generate_with_tools(
                challenge.prompt,
                AGENT_TOOL_DECLARATIONS,
                run_challenge_tool,
                _SYSTEM_INSTRUCTION,
            )
        except LLMError as exc:
            if not self._closed:
                self._busy = False
                self._show(f"Deu erro: {exc}", error=True)
            return
        if self._closed:
            return
        self._user_answer = answer
        self._user_correct = check_solution(challenge, answer)
        self._agent_answer = final.strip()
        self._agent_correct = check_solution(challenge, self._agent_answer)
        self._agent_steps.clear()
        for row in format_step_list(steps):
            self._agent_steps.append(row)
        self._busy = False
        self._phase = "compare"
        self._status, self._error = "", False
        self._comparison_summary = self._summarize()
        self.changed.emit()

    def _start_play(self) -> None:
        self._phase = "play"
        self._busy = False
        self._user_steps.clear()
        self._agent_steps.clear()
        self._user_answer = ""
        self._agent_answer = ""
        self._user_correct = False
        self._agent_correct = False
        self._comparison_summary = ""
        self._status, self._error = "", False
        self.changed.emit()

    def _show(self, status: str, *, error: bool = False) -> None:
        self._status, self._error = status, error
        self.changed.emit()

    def _summarize(self) -> str:
        if self._user_correct and self._agent_correct:
            verdict = "Os dois acertaram!"
        elif self._user_correct:
            verdict = "Você acertou e o Agente errou! 🎉"
        elif self._agent_correct:
            verdict = "O Agente acertou e você errou."
        else:
            verdict = "Ninguém acertou desta vez."
        return (
            f"{verdict} Você usou {_count(self.userToolCount)}; "
            f"o Agente usou {_count(self.agentToolCount)}."
        )


def _count(tools: int) -> str:
    return f"{tools} ferramenta" if tools == 1 else f"{tools} ferramentas"
