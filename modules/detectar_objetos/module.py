"""
Módulo "Detectar objetos": o aluno aponta a câmera para a sala e vê caixas ao
redor das coisas, com o nome em português e a confiança.

Recursos por entrada: o controller (detecções só em memória), a câmera da
prévia e as tarefas da tela, liberados em exit(). O detector ONNX carrega na
primeira detecção, em thread, e fica no módulo entre entradas; close() o solta.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine

from modules.base import Module
from modules.detectar_objetos.controller import ObjectDetectorController
from modules.detectar_objetos.detector import ObjectDetector


class ObjectDetectorModule(Module):
    id = "detectar_objetos"
    title = "Detectar objetos"
    summary = "Encontra objetos e desenha caixas na câmera"

    def __init__(self, services):
        super().__init__(services)
        self.controller: ObjectDetectorController | None = None
        self.detector = None
        self._load_lock = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()

    def unavailable_reason(self) -> str | None:
        if self.services.camera is None:
            return "Câmera desativada: ligue [camera] enabled em config/settings.toml."
        return None

    async def enter(self, go_back: Callable[[], None]) -> ObjectDetectorController:
        self.controller = ObjectDetectorController(
            self.title, go_back, self.services.camera, self._get_detector, self._spawn
        )
        self.controller.start()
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
        self.detector = None

    async def _get_detector(self):
        async with self._load_lock:
            if self.detector is None:
                self.detector = await asyncio.to_thread(ObjectDetector)
        return self.detector

    def _spawn(self, coro: Coroutine) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
