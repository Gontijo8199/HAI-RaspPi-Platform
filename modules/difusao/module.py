"""
Módulo "Como funciona a Difusão": quatro cenas prontas mostram a imagem nascendo
do ruído e, com chave da IA, a criança descreve a própria cena para ver o mesmo
cronograma de remoção de ruído.

Recursos por entrada: o controller (quadros só em memória), o microfone do
ditado e as tarefas da tela, encerrados em exit().
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.difusao.controller import DiffusionController


class DiffusionModule(Module):
    id = "difusao"
    title = "Como funciona a Difusão"
    summary = "Veja uma imagem nascer do ruído passo a passo"
    uses_speech = True

    def __init__(self, services):
        super().__init__(services)
        self.controller: DiffusionController | None = None
        self._tasks: set[asyncio.Task] = set()

    def unavailable_reason(self) -> str | None:
        return None

    async def enter(self, go_back: Callable[[], None]) -> DiffusionController:
        self.controller = DiffusionController(
            self.title, go_back, self.services, self.services.llm, self._spawn
        )
        return self.controller

    async def exit(self) -> None:
        controller, self.controller = self.controller, None
        if controller is not None:
            controller.close()
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if controller is not None:
            await controller.shutdown()

    def _spawn(self, coro: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
