"""
Módulo "Como funciona a Difusão": trajetórias pré-computadas mostram a imagem
nascendo do ruído, sem chamar a IA e sem gravar nada em disco.

O controller mantém os quadros só em memória; exit() os libera.
"""

from __future__ import annotations

from collections.abc import Callable

from modules.base import Module
from modules.difusao.controller import DiffusionController


class DiffusionModule(Module):
    id = "difusao"
    title = "Como funciona a Difusão"
    summary = "Veja uma imagem nascer do ruído passo a passo"
    uses_speech = False

    def __init__(self, services):
        super().__init__(services)
        self.controller: DiffusionController | None = None

    async def enter(self, go_back: Callable[[], None]) -> DiffusionController:
        self.controller = DiffusionController(self.title, go_back)
        return self.controller

    async def exit(self) -> None:
        controller, self.controller = self.controller, None
        if controller is not None:
            controller.close()
