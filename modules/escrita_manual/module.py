"""
Módulo "Ler escrita manual": o aluno desenha um dígito de 0 a 9 e vê a rede
MNIST prever e mostrar a confiança de cada número.

Recursos por entrada: o controller (grade e previsões só em memória) e as
tarefas da tela, canceladas em exit(). O classificador ONNX carrega na primeira
previsão, em thread, e fica no módulo entre entradas; close() o solta.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.escrita_manual.classifier import DigitClassifier
from modules.escrita_manual.controller import HandwritingController


class HandwritingModule(Module):
    id = "escrita_manual"
    title = "Ler escrita manual"
    summary = "Desenhe um dígito e veja a IA reconhecer"

    def __init__(self, services):
        super().__init__(services)
        self.controller: HandwritingController | None = None
        self.classifier: DigitClassifier | None = None
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()

    async def enter(self, go_back: Callable[[], None]) -> HandwritingController:
        self.controller = HandwritingController(
            self.title, go_back, self._get_classifier, self._spawn
        )
        return self.controller

    async def exit(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if self.controller is not None:
            self.controller.close()
        self.controller = None

    async def close(self) -> None:
        self.classifier = None

    async def _get_classifier(self) -> DigitClassifier:
        async with self._lock:
            if self.classifier is None:
                self.classifier = await asyncio.to_thread(DigitClassifier)
        return self.classifier

    def _spawn(self, coro: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
