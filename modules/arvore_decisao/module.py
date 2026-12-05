"""
Módulo "Árvores de Decisão": o aluno ajusta a profundidade da árvore e vê a
acurácia no treino e no teste, descobrindo na prática o subajuste e o
overfitting. A tela também destaca o caminho de um exemplo sorteado.
"""

from __future__ import annotations

from collections.abc import Callable

from modules.arvore_decisao.controller import DecisionTreeController
from modules.base import Module


class DecisionTreeModule(Module):
    id = "arvore_decisao"
    title = "Árvores de Decisão"
    summary = "Veja regras, profundidade e overfitting"

    def __init__(self, services):
        super().__init__(services)
        self.controller: DecisionTreeController | None = None

    async def enter(self, go_back: Callable[[], None]) -> DecisionTreeController:
        self.controller = DecisionTreeController(self.title, go_back)
        return self.controller

    async def exit(self) -> None:
        if self.controller is not None:
            self.controller.close()
        self.controller = None
