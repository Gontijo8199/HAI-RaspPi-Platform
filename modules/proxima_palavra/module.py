"""
Módulo "Próxima Palavra": o aluno adivinha e constrói a resposta de um LLM
palavra a palavra.

Recursos por entrada: o controller (texto e probabilidades em memória), a
tarefa da previsão e o microfone do ditado. exit() cancela a tarefa e fecha o
microfone; o cliente LLM compartilhado continua vivo.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.proxima_palavra.controller import NextWordController


class NextWordModule(Module):
    id = "proxima_palavra"
    title = "Próxima Palavra"
    summary = "Adivinhe e construa texto junto com o LLM"
    uses_speech = True

    def __init__(self, services):
        super().__init__(services)
        self.controller: NextWordController | None = None
        self._tasks: set[asyncio.Task] = set()

    def unavailable_reason(self) -> str | None:
        return self.services.llm_problem

    async def enter(self, go_back: Callable[[], None]) -> NextWordController:
        self.controller = NextWordController(
            self.title, go_back, self.services.llm, self.services, self._spawn
        )
        return self.controller

    async def exit(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if self.controller is not None:
            await self.controller.close()
        self.controller = None

    def _spawn(self, coro: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
