"""
Módulo "Você contra a IA": o aluno investiga uma missão com quatro ferramentas
e compara, lado a lado, seu caminho com o de um Agente de IA que resolve a
mesma missão. Usa o cliente LLM compartilhado.

Recursos por entrada: o controller e a tarefa de comparação, cancelada em
exit() para que nenhum resultado atrasado alcance a tela.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.contra_agente.controller import VsAgentController


class VsAgentModule(Module):
    id = "contra_agente"
    title = "Você contra a IA"
    summary = "Resolva com ferramentas e compare com um agente"

    def __init__(self, services):
        super().__init__(services)
        self.controller: VsAgentController | None = None
        self._tasks: set[asyncio.Task] = set()

    def unavailable_reason(self) -> str | None:
        return self.services.llm_problem

    async def enter(self, go_back: Callable[[], None]) -> VsAgentController:
        self.controller = VsAgentController(self.title, go_back, self.services.llm, self._spawn)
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
