"""
Q-Learning didático num labirinto 7×7: a criança muda a recompensa e vê o que a IA aprende.

Sem Qt. O estado é só a célula (49 posições) e a Q-table tem shape (7, 7, 4), então
treinar centenas de episódios é instantâneo no Raspberry Pi e as setas da política
cabem na grade.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass

import numpy as np

SIZE = 7
START = (1, 1)
COIN = (5, 5)
GHOST = (3, 3)
MAX_STEPS = 60
ACTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
ARROWS = ("↑", "↓", "←", "→")
ALPHA = 0.2
GAMMA = 0.98
SEED = 7
WANDER_REWARD = 4.0
COIN_REWARD = 10.0
GHOST_PENALTY = -20.0
WALL_PENALTY = -5.0
STEP_COST = -1.0

WALLS = (
    (1, 1, 1, 1, 1, 1, 1),
    (1, 0, 0, 1, 0, 0, 1),
    (1, 1, 0, 1, 0, 1, 1),
    (1, 0, 0, 0, 0, 0, 1),
    (1, 0, 1, 1, 1, 0, 1),
    (1, 0, 0, 0, 0, 0, 1),
    (1, 1, 1, 1, 1, 1, 1),
)


@dataclass
class RewardConfig:
    """Quais sinais de recompensa valem. O padrão é o "Objetivo ideal"."""

    coin: bool = True
    ghost: bool = True
    step_cost: bool = True
    wander: bool = False
    wall_penalty: bool = True


def is_wall(row: int, col: int) -> bool:
    return bool(WALLS[row][col])


def _manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class PacManQLearner:
    """Agente tabular que aprende a chegar à moeda desviando do fantasma."""

    def __init__(self, epsilon: float = 0.3):
        self.rewards = RewardConfig()
        self.epsilon = epsilon
        self.reset()

    def reset(self) -> None:
        self.q = np.zeros((SIZE, SIZE, len(ACTIONS)))
        self.episodes = 0
        self._rng = random.Random(SEED)
        self._recent: deque[tuple[float, bool]] = deque(maxlen=20)
        self.reset_demo()

    def reset_demo(self) -> None:
        self.demo_pos = START
        self.demo_trail: list[tuple[int, int]] = [START]
        self.demo_done = False
        self.demo_steps = 0
        self.demo_event = ""

    def train_episodes(self, count: int) -> None:
        for _ in range(max(0, int(count))):
            self._train_episode()

    def step_demo(self) -> dict:
        if self.demo_done:
            self.reset_demo()
        action = self._demo_action(*self.demo_pos)
        reward, row, col, success = self._move(*self.demo_pos, action)
        if (row, col) != self.demo_pos:
            self.demo_pos = (row, col)
        self.demo_steps += 1
        self.demo_event = ""
        self.demo_trail.append(self.demo_pos)
        if len(self.demo_trail) > 15:
            self.demo_trail.pop(0)
        if success:
            self.demo_done = True
            self.demo_event = "coin"
        elif self.rewards.ghost and self.demo_pos == GHOST:
            self.demo_event = "ghost"
        elif self.demo_steps >= MAX_STEPS:
            self.demo_done = True
        return self.snapshot()

    def policy_grid(self) -> list[list[str]]:
        grid: list[list[str]] = []
        for row in range(SIZE):
            line: list[str] = []
            for col in range(SIZE):
                values = self.q[row, col]
                if is_wall(row, col) or not np.any(values):
                    line.append("")
                else:
                    line.append(ARROWS[int(np.argmax(values))])
            grid.append(line)
        return grid

    def snapshot(self) -> dict:
        return {
            "size": SIZE,
            "walls": [list(row) for row in WALLS],
            "agent": list(self.demo_pos),
            "coin": list(COIN),
            "ghost": list(GHOST),
            "trail": [list(p) for p in self.demo_trail],
            "arrows": self.policy_grid(),
            "done": self.demo_done,
            "event": self.demo_event,
        }

    def summary(self) -> dict:
        if self._recent:
            avg = sum(reward for reward, _ in self._recent) / len(self._recent)
            wins = sum(1 for _, success in self._recent if success)
            win_rate = 100.0 * wins / len(self._recent)
        else:
            avg = 0.0
            win_rate = 0.0
        return {
            "episodes": self.episodes,
            "avg_reward": round(avg, 1),
            "win_rate": round(win_rate, 1),
            "insight": self._insight(win_rate),
        }

    def _train_episode(self) -> None:
        row, col = START
        total = 0.0
        success = False
        for _ in range(MAX_STEPS):
            old_row, old_col = row, col
            action = self._choose_action(old_row, old_col, explore=True)
            reward, row, col, success = self._move(old_row, old_col, action)
            target = reward if success else reward + GAMMA * float(self.q[row, col].max())
            current = float(self.q[old_row, old_col, action])
            self.q[old_row, old_col, action] = current + ALPHA * (target - current)
            total += reward
            if success:
                break
        self.episodes += 1
        self._recent.append((total, success))

    def _move(self, row: int, col: int, action: int) -> tuple[float, int, int, bool]:
        dr, dc = ACTIONS[action]
        next_row, next_col = row + dr, col + dc
        reward = STEP_COST if self.rewards.step_cost else 0.0
        if is_wall(next_row, next_col):
            if self.rewards.wall_penalty:
                reward += WALL_PENALTY
            return reward, row, col, False
        if self.rewards.wander and _manhattan((next_row, next_col), COIN) > _manhattan(
            (row, col), COIN
        ):
            reward += WANDER_REWARD
        if self.rewards.ghost and (next_row, next_col) == GHOST:
            reward += GHOST_PENALTY
        if self.rewards.coin and (next_row, next_col) == COIN:
            return reward + COIN_REWARD, next_row, next_col, True
        return reward, next_row, next_col, False

    def _choose_action(self, row: int, col: int, *, explore: bool) -> int:
        if explore and self._rng.random() < self.epsilon:
            return self._rng.randrange(len(ACTIONS))
        values = self.q[row, col]
        best = np.flatnonzero(values == values.max())
        return int(self._rng.choice(best))

    def _demo_action(self, row: int, col: int) -> int:
        if self._rng.random() < 0.05:
            return self._rng.randrange(len(ACTIONS))
        values = self.q[row, col]
        if not np.any(values):
            free = [
                action for action, (dr, dc) in enumerate(ACTIONS) if not is_wall(row + dr, col + dc)
            ]
            return int(self._rng.choice(free or [0]))
        best = np.flatnonzero(values == values.max())
        return int(self._rng.choice(best))

    def _insight(self, win_rate: float) -> str:
        if not self.episodes:
            return "Toque em +50 episódios para a IA começar a aprender."
        if not self.rewards.ghost:
            return "Sem medo do fantasma, a IA atravessa o atalho do meio sem hesitar."
        if not self.rewards.coin:
            if self.rewards.wander:
                return "Passear também dá pontos! O Pac-Man aprende a andar sem rumo em vez de buscar a moeda."
            return "Sem recompensa pela moeda, a IA não tem motivo nenhum para buscá-la."
        if self.rewards.wander:
            return (
                "Passear também dá pontos: o Pac-Man fica circulando em vez de ir direto à moeda."
            )
        if win_rate >= 75:
            return "A IA aprendeu o caminho: ela pega a moeda quase sempre."
        if win_rate >= 40:
            return "A IA está no caminho certo, mas ainda erra em alguns episódios."
        return "A IA ainda está explorando. Treine mais episódios ou diminua a exploração."
