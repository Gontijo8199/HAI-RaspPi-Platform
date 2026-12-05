"""
Módulo "Segmentar imagem": o aluno tira uma foto da câmera e vê regiões
coloridas; tocar na foto destaca o objeto sob o dedo.

Recursos por entrada: o controller, a prévia da câmera e as tarefas da tela,
canceladas em exit(). O segmentador é barato sem modelo e caro com ONNX, então
fica no módulo entre entradas e só é solto em close().
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.segmentar_imagem.controller import SegmenterController
from modules.segmentar_imagem.segmenter import ImageSegmenter


class SegmenterModule(Module):
    id = "segmentar_imagem"
    title = "Segmentar imagem"
    summary = "Separa objetos e regiões em uma foto"

    def __init__(self, services):
        super().__init__(services)
        self.controller: SegmenterController | None = None
        self.segmenter: ImageSegmenter | None = None
        self._tasks: set[asyncio.Task] = set()

    def unavailable_reason(self) -> str | None:
        if self.services.camera is None:
            return "Câmera desativada: ligue [camera] enabled em config/settings.toml."
        return None

    async def enter(self, go_back: Callable[[], None]) -> SegmenterController:
        if self.segmenter is None:
            self.segmenter = await asyncio.to_thread(ImageSegmenter)
        self.controller = SegmenterController(
            self.title, go_back, self.services.camera, self.segmenter, self._spawn
        )
        self.controller.start()
        return self.controller

    async def exit(self) -> None:
        if self.controller is not None:
            self.controller.close()
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        self.controller = None

    async def close(self) -> None:
        self.segmenter = None

    def _spawn(self, coro: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
