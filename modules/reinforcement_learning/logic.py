"""
Q-Learning didático num labirinto: a criança muda a recompensa e vê o que a IA
aprende.

Sem Qt. O estado é a célula, o conjunto de moedas que ainda faltam e nenhuma
informação escondida: o Q-table é `numpy` com shape (linhas, colunas, moedas, 4),
então treinar centenas de episódios é instantâneo no Raspberry Pi. Há dois
modos: o Normal é o labirinto 9×7 original, com dois fantasmas; o Difícil tem
13×10, quatro moedas, dois fantasmas vermelhos parados e um roxo que percorre um
trajeto pseudo-aleatório determinístico. Com "Evitar fantasma" ligado, encostar
em qualquer fantasma mata o episódio na hora (-30). Sem a recompensa, o fantasma
é só decoração e o agente atravessa o atalho.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass

import numpy as np

ROWS = 7
COLS = 9
SIZE = ROWS
START = (1, 1)
COINS = ((1, 7), (5, 7), (5, 5))
COIN = COINS[0]
GHOST_ROUTES = (
    ((1, 4),),
    ((3, 3), (2, 3), (1, 3), (2, 3)),
)
GHOST = GHOST_ROUTES[0][0]
MAX_STEPS = 80
ACTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
ARROWS = ("↑", "↓", "←", "→")
ALPHA = 0.05
GAMMA = 0.95
SEED = 7
WANDER_REWARD = 4.0
COIN_REWARD = 10.0
GHOST_PENALTY = -30.0
WALL_PENALTY = -5.0
STEP_COST = -1.0
COIN_STATES = 1 << len(COINS)

EVENT_MESSAGES = {
    "win": "Pegou todas as moedas!",
    "ghost": "Pegou o fantasma!",
    "timeout": "Tempo esgotado!",
}

_MAZE = (
    "#########",
    "#S......#",
    "#...#...#",
    "#.#.#.#.#",
    "#...#...#",
    "#.......#",
    "#########",
)
WALLS = tuple(tuple(cell == "#" for cell in line) for line in _MAZE)

HARD_ROWS = 10
HARD_COLS = 13
HARD_START = (4, 6)
HARD_COINS = ((2, 2), (2, 10), (7, 2), (7, 10))
HARD_MAX_STEPS = 80

_HARD_MAZE = (
    "#############",
    "#...........#",
    "#...........#",
    "#.##.#.##...#",
    "#...........#",
    "#.##.#.##...#",
    "#...........#",
    "#...........#",
    "#...........#",
    "#############",
)
HARD_WALLS = tuple(tuple(cell == "#" for cell in line) for line in _HARD_MAZE)


def _ring(rows: int, cols: int) -> tuple[tuple[int, int], ...]:
    return (
        tuple((1, col) for col in range(1, cols - 1))
        + tuple((row, cols - 2) for row in range(2, rows - 1))
        + tuple((rows - 2, col) for col in range(cols - 3, 0, -1))
        + tuple((row, 1) for row in range(rows - 3, 1, -1))
    )


def _patrol(
    ring: tuple[tuple[int, int], ...], length: int, seed: int
) -> tuple[tuple[int, int], ...]:
    rng = random.Random(seed)
    steps = [1] * ((length + len(ring)) // 2) + [-1] * ((length - len(ring)) // 2)
    rng.shuffle(steps)
    index = 0
    route = [ring[index]]
    for delta in steps:
        index = (index + delta) % len(ring)
        route.append(ring[index])
    return tuple(route[:-1])


HARD_PATROL = _patrol(_ring(HARD_ROWS, HARD_COLS), 52, 17)
HARD_GHOST_ROUTES = (
    ((3, 6),),
    ((5, 6),),
    HARD_PATROL,
)


@dataclass(frozen=True)
class Maze:
    rows: int
    cols: int
    start: tuple[int, int]
    coins: tuple[tuple[int, int], ...]
    ghost_routes: tuple[tuple[tuple[int, int], ...], ...]
    walls: tuple[tuple[bool, ...], ...]
    max_steps: int


NORMAL_MAZE = Maze(ROWS, COLS, START, COINS, GHOST_ROUTES, WALLS, MAX_STEPS)
HARD_MAZE = Maze(
    HARD_ROWS,
    HARD_COLS,
    HARD_START,
    HARD_COINS,
    HARD_GHOST_ROUTES,
    HARD_WALLS,
    HARD_MAX_STEPS,
)
MAZES = {"normal": NORMAL_MAZE, "hard": HARD_MAZE}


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


def _coin_bit(cell: tuple[int, int], coins: tuple[tuple[int, int], ...]) -> int:
    for index, coin in enumerate(coins):
        if cell == coin:
            return 1 << index
    return 0


def _nearest_coin(
    cell: tuple[int, int], mask: int, coins: tuple[tuple[int, int], ...]
) -> tuple[int, int] | None:
    remaining = [coin for index, coin in enumerate(coins) if not mask & (1 << index)]
    if not remaining:
        return None
    return min(remaining, key=lambda coin: _manhattan(cell, coin))


class PacManQLearner:
    """Agente tabular que aprende a pegar todas as moedas desviando dos fantasmas."""

    def __init__(self, difficulty: str = "normal", epsilon: float = 0.3):
        self.difficulty = difficulty if difficulty in MAZES else "normal"
        self.maze = MAZES[self.difficulty]
        self.rewards = RewardConfig()
        self.epsilon = epsilon
        self.reset()

    def reset(self) -> None:
        self.q = np.zeros((self.maze.rows, self.maze.cols, 1 << len(self.maze.coins), len(ACTIONS)))
        self.episodes = 0
        self._rng = random.Random(SEED)
        self._recent: deque[tuple[float, bool, bool]] = deque(maxlen=20)
        self.reset_demo()

    def reset_demo(self) -> None:
        self.demo_pos = self.maze.start
        self.demo_mask = 0
        self.demo_trail: list[tuple[int, int]] = [self.maze.start]
        self.demo_done = False
        self.demo_steps = 0
        self.demo_reward = 0.0
        self.demo_event = ""
        self.demo_message = ""

    def train_episodes(self, count: int) -> None:
        for _ in range(max(0, int(count))):
            self._train_episode()

    def ghost_positions(self, step: int) -> list[tuple[int, int]]:
        return [route[step % len(route)] for route in self.maze.ghost_routes]

    def step_demo(self) -> dict:
        if self.demo_done:
            self.reset_demo()
        action = self._demo_action(*self.demo_pos, self.demo_mask)
        reward, row, col, mask, done, success, event = self._move(
            *self.demo_pos, self.demo_mask, action, self.demo_steps
        )
        if (row, col) != self.demo_pos:
            self.demo_pos = (row, col)
        self.demo_mask = mask
        self.demo_steps += 1
        self.demo_reward += reward
        self.demo_event = event
        self.demo_message = EVENT_MESSAGES.get(event, "")
        self.demo_trail.append(self.demo_pos)
        if len(self.demo_trail) > 18:
            self.demo_trail.pop(0)
        if done:
            self.demo_done = True
        elif self.demo_steps >= self.maze.max_steps:
            self.demo_done = True
            self.demo_event = "timeout"
            self.demo_message = EVENT_MESSAGES["timeout"]
        return self.snapshot()

    def policy_grid(self) -> list[list[str]]:
        grid: list[list[str]] = []
        for row in range(self.maze.rows):
            line: list[str] = []
            for col in range(self.maze.cols):
                values = self.q[row, col, 0]
                if self.maze.walls[row][col] or not np.any(values):
                    line.append("")
                else:
                    line.append(ARROWS[int(np.argmax(values))])
            grid.append(line)
        return grid

    def snapshot(self) -> dict:
        coins = self.maze.coins
        remaining = [
            list(coin) for index, coin in enumerate(coins) if not self.demo_mask & (1 << index)
        ]
        collected = [
            list(coin) for index, coin in enumerate(coins) if self.demo_mask & (1 << index)
        ]
        return {
            "rows": self.maze.rows,
            "cols": self.maze.cols,
            "size": self.maze.rows,
            "walls": [[int(cell) for cell in row] for row in self.maze.walls],
            "agent": list(self.demo_pos),
            "coins": remaining,
            "collected": collected,
            "ghosts": [list(cell) for cell in self.ghost_positions(self.demo_steps)],
            "ghostKinds": [
                "purple" if len(route) > 1 else "red" for route in self.maze.ghost_routes
            ],
            "trail": [list(point) for point in self.demo_trail],
            "arrows": self.policy_grid(),
            "done": self.demo_done,
            "event": self.demo_event,
            "message": self.demo_message,
            "steps": self.demo_steps,
            "reward": round(self.demo_reward, 1),
            "collected_count": len(coins) - len(remaining),
            "total_coins": len(coins),
        }

    def summary(self) -> dict:
        if self._recent:
            avg = sum(reward for reward, _, _ in self._recent) / len(self._recent)
            wins = sum(1 for _, success, _ in self._recent if success)
            deaths = sum(1 for _, _, died in self._recent if died)
            win_rate = 100.0 * wins / len(self._recent)
        else:
            avg = 0.0
            deaths = 0
            win_rate = 0.0
        return {
            "episodes": self.episodes,
            "avg_reward": round(avg, 1),
            "win_rate": round(win_rate, 1),
            "ghost_deaths": deaths,
            "insight": self._insight(win_rate),
        }

    def _train_episode(self) -> None:
        row, col, mask = self.maze.start[0], self.maze.start[1], 0
        total = 0.0
        success = False
        event = "timeout"
        for step in range(self.maze.max_steps):
            action = self._choose_action(row, col, mask, explore=True)
            reward, next_row, next_col, next_mask, done, success, event = self._move(
                row, col, mask, action, step
            )
            target = (
                reward
                if done
                else reward + GAMMA * float(self.q[next_row, next_col, next_mask].max())
            )
            current = float(self.q[row, col, mask, action])
            self.q[row, col, mask, action] = current + ALPHA * (target - current)
            total += reward
            row, col, mask = next_row, next_col, next_mask
            if done:
                break
        self.episodes += 1
        self._recent.append((total, success, event == "ghost"))

    def _move(
        self, row: int, col: int, mask: int, action: int, step: int
    ) -> tuple[float, int, int, int, bool, bool, str]:
        dr, dc = ACTIONS[action]
        next_row, next_col = row + dr, col + dc
        reward = STEP_COST if self.rewards.step_cost else 0.0
        if self.maze.walls[next_row][next_col]:
            if self.rewards.wall_penalty:
                reward += WALL_PENALTY
            return reward, row, col, mask, False, False, ""
        ghosts = self.ghost_positions(step)
        if self.rewards.ghost and (next_row, next_col) in ghosts:
            return reward + GHOST_PENALTY, next_row, next_col, mask, True, False, "ghost"
        if self.rewards.wander:
            target = _nearest_coin((next_row, next_col), mask, self.maze.coins)
            origin = _nearest_coin((row, col), mask, self.maze.coins)
            if (
                target is not None
                and origin is not None
                and _manhattan((next_row, next_col), target) > _manhattan((row, col), origin)
            ):
                reward += WANDER_REWARD
        if self.rewards.coin:
            bit = _coin_bit((next_row, next_col), self.maze.coins)
            if bit and not mask & bit:
                mask |= bit
                reward += COIN_REWARD
                if mask == (1 << len(self.maze.coins)) - 1:
                    return reward, next_row, next_col, mask, True, True, "win"
        next_ghosts = self.ghost_positions(step + 1)
        if self.rewards.ghost and (next_row, next_col) in next_ghosts:
            return reward + GHOST_PENALTY, next_row, next_col, mask, True, False, "ghost"
        return reward, next_row, next_col, mask, False, False, ""

    def _choose_action(self, row: int, col: int, mask: int, *, explore: bool) -> int:
        if explore and self._rng.random() < self.epsilon:
            return self._rng.randrange(len(ACTIONS))
        values = self.q[row, col, mask]
        best = np.flatnonzero(values == values.max())
        return int(self._rng.choice(best))

    def _demo_action(self, row: int, col: int, mask: int) -> int:
        if self._rng.random() < 0.05:
            return self._rng.randrange(len(ACTIONS))
        values = self.q[row, col, mask]
        if not np.any(values):
            free = [
                action
                for action, (dr, dc) in enumerate(ACTIONS)
                if not self.maze.walls[row + dr][col + dc]
            ]
            return int(self._rng.choice(free or [0]))
        best = np.flatnonzero(values == values.max())
        return int(self._rng.choice(best))

    def _insight(self, win_rate: float) -> str:
        train = "+500" if self.difficulty == "hard" else "+50"
        if not self.episodes:
            return f"Toque em {train} episódios para a IA começar a aprender."
        if not self.rewards.ghost:
            return "Sem medo do fantasma, a IA atravessa o atalho do meio sem hesitar."
        if not self.rewards.coin:
            if self.rewards.wander:
                return "Passear também dá pontos! O Pac-Man aprende a andar sem rumo em vez de buscar as moedas."
            return "Sem recompensa pelas moedas, a IA não tem motivo nenhum para buscá-las."
        if self.rewards.wander:
            return (
                "Passear também dá pontos: o Pac-Man fica circulando em vez de ir direto às moedas."
            )
        if win_rate >= 75:
            return "A IA aprendeu o caminho: ela pega as moedas quase sempre e evita os fantasmas."
        if win_rate >= 40:
            return "A IA está no caminho certo, mas ainda erra em alguns episódios."
        return "A IA ainda está explorando. Treine mais episódios ou diminua a exploração."
