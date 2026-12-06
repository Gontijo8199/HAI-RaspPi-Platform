"""
Módulo "Aprendizado por Reforço": um Pac-Man aprende por Q-Learning e a criança
muda a função de recompensa para ver como isso altera o comportamento. Tem dois
mapas: o Normal 9×7 e o Difícil 13×10 com fantasmas extras.

Recurso por entrada: só o controller, que guarda a Q-table e um QTimer de
animação; nada de rede, câmera, microfone ou tarefa assíncrona. exit() para o
timer e faz o controller ignorar chamadas atrasadas da página.
"""

from __future__ import annotations

from collections.abc import Callable

from modules.base import Module
from modules.reinforcement_learning.controller import RLController


class RLModule(Module):
    id = "reinforcement_learning"
    title = "Aprendizado por Reforço"
    summary = "Veja o agente aprender com recompensas"

    def __init__(self, services):
        super().__init__(services)
        self.controller: RLController | None = None

    async def enter(self, go_back: Callable[[], None]) -> RLController:
        self.controller = RLController(self.title, go_back)
        return self.controller

    async def exit(self) -> None:
        if self.controller is not None:
            self.controller.close()
        self.controller = None
