"""
Estado e ações da tela "Aprendizado por Reforço" (Page.qml só lê e chama isto).

Mudar uma recompensa ou um preset zera o treino de propósito: a criança vê a IA
reaprender do zero com a regra nova, em vez de misturar valores antigos.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from modules.reinforcement_learning.logic import PacManQLearner

DEMO_INTERVAL_MS = 220
REWARDS = ("coin", "ghost", "step_cost", "wander", "wall_penalty")
DIFFICULTIES = ("normal", "hard")
PRESETS = {
    "Objetivo ideal": (True, True, True, False, True),
    "Só passear (ruim)": (False, True, True, True, True),
    "Sem medo do fantasma": (True, False, True, False, True),
}


class RLController(QObject):
    changed = Signal()

    def __init__(self, title: str, go_back: Callable[[], None]):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._learner = PacManQLearner()
        self._show_arrows = False
        self._closed = False
        self._episodes = 0
        self._avg_reward = 0.0
        self._win_rate = 0.0
        self._ghost_deaths = 0
        self._insight = ""
        self._timer = QTimer(self)
        self._timer.setInterval(DEMO_INTERVAL_MS)
        self._timer.timeout.connect(self._tick)
        self._refresh()

    def _get_title(self) -> str:
        return self._title

    def _get_grid_data(self) -> dict:
        return self._learner.snapshot()

    def _get_episodes(self) -> int:
        return self._episodes

    def _get_avg_reward(self) -> float:
        return self._avg_reward

    def _get_win_rate(self) -> float:
        return self._win_rate

    def _get_ghost_deaths(self) -> int:
        return self._ghost_deaths

    def _get_insight(self) -> str:
        return self._insight

    def _get_playing(self) -> bool:
        return self._timer.isActive()

    def _get_show_arrows(self) -> bool:
        return self._show_arrows

    def _get_epsilon(self) -> float:
        return self._learner.epsilon

    def _get_difficulty(self) -> str:
        return self._learner.difficulty

    def _get_coin(self) -> bool:
        return self._learner.rewards.coin

    def _get_ghost(self) -> bool:
        return self._learner.rewards.ghost

    def _get_step_cost(self) -> bool:
        return self._learner.rewards.step_cost

    def _get_wander(self) -> bool:
        return self._learner.rewards.wander

    def _get_wall_penalty(self) -> bool:
        return self._learner.rewards.wall_penalty

    title = Property(str, _get_title, constant=True)
    gridData = Property("QVariant", _get_grid_data, notify=changed)
    episodes = Property(int, _get_episodes, notify=changed)
    avgReward = Property(float, _get_avg_reward, notify=changed)
    winRate = Property(float, _get_win_rate, notify=changed)
    ghostDeaths = Property(int, _get_ghost_deaths, notify=changed)
    insight = Property(str, _get_insight, notify=changed)
    playing = Property(bool, _get_playing, notify=changed)
    showArrows = Property(bool, _get_show_arrows, notify=changed)
    epsilon = Property(float, _get_epsilon, notify=changed)
    difficulty = Property(str, _get_difficulty, notify=changed)
    rewardCoin = Property(bool, _get_coin, notify=changed)
    rewardGhost = Property(bool, _get_ghost, notify=changed)
    rewardStep = Property(bool, _get_step_cost, notify=changed)
    rewardWander = Property(bool, _get_wander, notify=changed)
    rewardWall = Property(bool, _get_wall_penalty, notify=changed)

    @Slot(int)
    def trainEpisodes(self, count: int) -> None:
        if self._closed:
            return
        self._learner.train_episodes(count)
        self._refresh()
        self.changed.emit()

    @Slot()
    def togglePlay(self) -> None:
        if self._closed:
            return
        if self._timer.isActive():
            self._timer.stop()
        else:
            self._timer.start()
        self.changed.emit()

    @Slot()
    def stepOnce(self) -> None:
        if self._closed:
            return
        self._learner.step_demo()
        self.changed.emit()

    @Slot()
    def reset(self) -> None:
        if self._closed:
            return
        self._restart()

    @Slot()
    def toggleArrows(self) -> None:
        if self._closed:
            return
        self._show_arrows = not self._show_arrows
        self.changed.emit()

    @Slot(float)
    def setEpsilon(self, value: float) -> None:
        if self._closed:
            return
        value = float(value)
        if not math.isfinite(value):
            return
        self._learner.epsilon = max(0.0, min(1.0, value))
        self.changed.emit()

    @Slot(str)
    def setDifficulty(self, difficulty: str) -> None:
        if self._closed or difficulty not in DIFFICULTIES:
            return
        if difficulty == self._learner.difficulty:
            return
        self._timer.stop()
        epsilon = self._learner.epsilon
        rewards = self._learner.rewards
        self._learner = PacManQLearner(difficulty, epsilon)
        self._learner.rewards = rewards
        self._refresh()
        if difficulty == "hard":
            self._insight = "Modo Difícil! Labirinto maior: toque em +50 ou +500 para treinar."
        else:
            self._insight = "Modo Normal: labirinto 9×7 original."
        self.changed.emit()

    @Slot(str)
    def toggleReward(self, name: str) -> None:
        if self._closed or name not in REWARDS:
            return
        current = getattr(self._learner.rewards, name)
        setattr(self._learner.rewards, name, not current)
        self._restart(note=True)

    @Slot(str)
    def applyPreset(self, name: str) -> None:
        preset = PRESETS.get(name)
        if self._closed or preset is None:
            return
        for name_, value in zip(REWARDS, preset):
            setattr(self._learner.rewards, name_, value)
        self._restart(note=True)

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        self._closed = True
        self._timer.stop()

    def _restart(self, *, note: bool = False) -> None:
        self._timer.stop()
        self._learner.reset()
        self._refresh()
        if note:
            train = "+500" if self._learner.difficulty == "hard" else "+200"
            self._insight = f"Regra alterada! Toque em +50 ou {train} para a IA aprender de novo."
        self.changed.emit()

    def _tick(self) -> None:
        if self._closed:
            self._timer.stop()
            return
        self._learner.step_demo()
        self.changed.emit()

    def _refresh(self) -> None:
        data = self._learner.summary()
        self._episodes = data["episodes"]
        self._avg_reward = data["avg_reward"]
        self._win_rate = data["win_rate"]
        self._ghost_deaths = data["ghost_deaths"]
        self._insight = data["insight"]
