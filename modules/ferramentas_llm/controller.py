"""
Estado e ações da tela "IA com Ferramentas" (Page.qml só lê e chama isto).

A resposta e os passos das ferramentas vêm de LLMClient.generate_with_tools;
este controller só os organiza para a tela e verifica a resposta com logic.py.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine

from PySide6.QtCore import Property, QObject, Signal, Slot

from api.llm_client import LLMError
from modules.ferramentas_llm.logic import (
    MISSIONS,
    evaluate_answer,
    execute_tool,
    selected_declarations,
)
from ui.models import ListModel

SYSTEM_INSTRUCTION = (
    "Você é uma IA que responde perguntas de alunos da Escola Horizonte Azul. "
    "Você NÃO sabe os dados da escola de cabeça: SEMPRE chame as ferramentas disponíveis "
    "para consultar documentos, agenda e SEMPRE use a ferramenta calcular para qualquer conta "
    "matemática (nunca faça contas de cabeça). Depois de coletar os dados, responda em "
    "português brasileiro em até duas frases."
)

_TOOL_ALIASES = {
    "docs": "buscar_documentos",
    "calc": "calcular",
    "agenda": "consultar_agenda",
    "documentos": "buscar_documentos",
    "calculadora": "calcular",
}


class ToolsLabController(QObject):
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
        self._mission_index = 0
        self._tools = {
            "buscar_documentos": False,
            "calcular": False,
            "consultar_agenda": False,
        }
        self._steps = ListModel(["kind", "title", "detail"], self)
        self._busy = False
        self._answer = ""
        self._verdict = ""
        self._lesson = ""
        self._answer_correct = False
        self._has_result = False
        self._status = ""
        self._error = False
        self._closed = False

    def _get_title(self) -> str:
        return self._title

    def _get_mission_index(self) -> int:
        return self._mission_index

    def _get_mission_title(self) -> str:
        return MISSIONS[self._mission_index].title

    def _get_mission_question(self) -> str:
        return MISSIONS[self._mission_index].question

    def _get_mission_hint(self) -> str:
        return MISSIONS[self._mission_index].answer_hint

    def _get_tool_docs(self) -> bool:
        return self._tools["buscar_documentos"]

    def _get_tool_calc(self) -> bool:
        return self._tools["calcular"]

    def _get_tool_agenda(self) -> bool:
        return self._tools["consultar_agenda"]

    def _get_busy(self) -> bool:
        return self._busy

    def _get_answer(self) -> str:
        return self._answer

    def _get_verdict(self) -> str:
        return self._verdict

    def _get_lesson(self) -> str:
        return self._lesson

    def _get_answer_correct(self) -> bool:
        return self._answer_correct

    def _get_has_result(self) -> bool:
        return self._has_result

    def _get_steps(self) -> ListModel:
        return self._steps

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    title = Property(str, _get_title, constant=True)
    missionIndex = Property(int, _get_mission_index, notify=changed)
    missionTitle = Property(str, _get_mission_title, notify=changed)
    missionQuestion = Property(str, _get_mission_question, notify=changed)
    missionRequiredHint = Property(str, _get_mission_hint, notify=changed)
    toolDocs = Property(bool, _get_tool_docs, notify=changed)
    toolCalc = Property(bool, _get_tool_calc, notify=changed)
    toolAgenda = Property(bool, _get_tool_agenda, notify=changed)
    busy = Property(bool, _get_busy, notify=changed)
    answer = Property(str, _get_answer, notify=changed)
    verdict = Property(str, _get_verdict, notify=changed)
    lesson = Property(str, _get_lesson, notify=changed)
    answerCorrect = Property(bool, _get_answer_correct, notify=changed)
    hasResult = Property(bool, _get_has_result, notify=changed)
    steps = Property(QObject, _get_steps, constant=True)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)

    @Slot(int)
    def selectMission(self, index: int) -> None:
        if self._closed or self._busy or not 0 <= index < len(MISSIONS):
            return
        if index == self._mission_index:
            return
        self._mission_index = index
        self._reset_result()
        self._status = ""
        self._error = False
        self.changed.emit()

    @Slot(str)
    def toggleTool(self, name: str) -> None:
        if self._closed or self._busy:
            return
        tool = _TOOL_ALIASES.get(name, name)
        if tool not in self._tools:
            return
        self._tools[tool] = not self._tools[tool]
        self.changed.emit()

    @Slot()
    def ask(self) -> None:
        if self._closed or self._busy:
            return
        mission = MISSIONS[self._mission_index]
        declarations = selected_declarations(
            self._tools["buscar_documentos"],
            self._tools["calcular"],
            self._tools["consultar_agenda"],
        )
        self._busy = True
        self._error = False
        self._status = "Pensando com as ferramentas escolhidas…"
        self._reset_result()
        self.changed.emit()
        self._spawn(self._ask(mission, declarations))

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        self._closed = True

    async def _ask(self, mission, declarations: list[dict]) -> None:
        try:
            answer, raw_steps = await self._llm.generate_with_tools(
                mission.question,
                declarations,
                execute_tool,
                system_instruction=SYSTEM_INSTRUCTION,
            )
        except LLMError as exc:
            if not self._closed:
                self._busy = False
                self._error = True
                self._status = f"Deu erro: {exc}"
                self.changed.emit()
            return
        if self._closed:
            return
        tools_used = self._fill_steps(raw_steps)
        result = evaluate_answer(mission, answer, tools_used)
        self._busy = False
        self._answer = answer.strip()
        self._verdict = result["verdict"]
        self._lesson = result["lesson"]
        self._answer_correct = result["correct"]
        self._has_result = True
        self._status = ""
        self.changed.emit()

    def _fill_steps(self, raw_steps: list[dict]) -> list[str]:
        self._steps.clear()
        used: list[str] = []
        for step in raw_steps:
            kind = step.get("type")
            if kind == "tool_call":
                name = str(step.get("name", ""))
                used.append(name)
                args = _args_text(step.get("args"))
                title = f"🔧 {name}({args})" if args else f"🔧 {name}"
                self._steps.append({"kind": "call", "title": title, "detail": ""})
            elif kind == "tool_result" and self._steps.rowCount():
                detail = str(step.get("result", ""))
                self._steps.update(self._steps.rowCount() - 1, detail=f"→ {detail}")
        return used

    def _reset_result(self) -> None:
        self._answer = ""
        self._verdict = ""
        self._lesson = ""
        self._answer_correct = False
        self._has_result = False
        self._steps.clear()


def _args_text(args: object) -> str:
    if not isinstance(args, dict):
        return ""
    text = ", ".join(
        f'"{value}"' if isinstance(value, str) else str(value) for value in args.values()
    )
    return text if len(text) <= 80 else text[:79] + "…"
