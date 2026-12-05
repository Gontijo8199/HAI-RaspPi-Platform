"""
Módulo "IA com Ferramentas": o aluno liga ferramentas de uma base fictícia da
Escola Horizonte Azul e vê a IA acertar em vez de alucinar.

Recursos por entrada: o controller e a tarefa da pergunta, cancelada em exit().
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.ferramentas_llm.controller import ToolsLabController


class ToolsLabModule(Module):
    id = "ferramentas_llm"
    title = "IA com Ferramentas"
    summary = "Descubra como ferramentas evitam alucinações"

    def __init__(self, services):
        super().__init__(services)
        self.controller: ToolsLabController | None = None
        self._tasks: set[asyncio.Task] = set()

    def unavailable_reason(self) -> str | None:
        return self.services.llm_problem

    async def enter(self, go_back: Callable[[], None]) -> ToolsLabController:
        self.controller = ToolsLabController(self.title, go_back, self.services.llm, self._spawn)
        return self.controller

    async def exit(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if self.controller is not None:
            self.controller.close()
        self.controller = None

    def _spawn(self, coro: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
