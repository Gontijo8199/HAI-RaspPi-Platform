"""
Módulo "Peixe ou Lixo": o aluno rotula figuras do oceano, treina um KNN de
verdade com esses rótulos e vê a acurácia em figuras novas.

Recursos por entrada: só o controller (rótulos e resultados em memória).
Nenhum serviço compartilhado é usado, então o módulo abre sempre.
"""

from __future__ import annotations

from collections.abc import Callable

from modules.base import Module
from modules.peixe_lixo.controller import FishTrashController


class FishTrashModule(Module):
    id = "peixe_lixo"
    title = "Peixe ou Lixo"
    summary = "Ensine uma IA a limpar o oceano"

    def __init__(self, services):
        super().__init__(services)
        self.controller: FishTrashController | None = None

    async def enter(self, go_back: Callable[[], None]) -> FishTrashController:
        self.controller = FishTrashController(self.title, go_back)
        return self.controller

    async def exit(self) -> None:
        if self.controller is not None:
            self.controller.close()
        self.controller = None
