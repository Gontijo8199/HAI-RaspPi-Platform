"""Lógica do módulo Aprendizado por Reforço (logic.py): Q-Learning sem Qt."""

from collections import deque

from modules.reinforcement_learning.logic import (
    ACTIONS,
    COIN,
    GHOST,
    START,
    PacManQLearner,
    RewardConfig,
    is_wall,
)


def shortest_path(avoid_ghost: bool) -> list[tuple[int, int]]:
    previous: dict[tuple[int, int], tuple[int, int] | None] = {START: None}
    queue = deque([START])
    while queue:
        cell = queue.popleft()
        if cell == COIN:
            path = []
            while cell is not None:
                path.append(cell)
                cell = previous[cell]
            return path[::-1]
        for dr, dc in ACTIONS:
            neighbor = (cell[0] + dr, cell[1] + dc)
            if neighbor in previous or is_wall(*neighbor):
                continue
            if avoid_ghost and neighbor == GHOST:
                continue
            previous[neighbor] = cell
            queue.append(neighbor)
    return []


def test_labirinto_tem_inicio_moeda_e_fantasma_livres():
    assert not is_wall(*START)
    assert not is_wall(*COIN)
    assert not is_wall(*GHOST)
    assert START == (1, 1)
    assert COIN == (5, 5)


def test_fantasma_esta_num_atalho_mais_curto_que_o_desvio_seguro():
    safe = shortest_path(avoid_ghost=True)
    free = shortest_path(avoid_ghost=False)
    assert GHOST in free
    assert GHOST not in safe
    assert len(free) < len(safe)


def test_configuracao_padrao_aprende_a_pegar_a_moeda_desviando_do_fantasma():
    agent = PacManQLearner()
    agent.train_episodes(300)
    summary = agent.summary()
    assert summary["episodes"] == 300
    assert summary["win_rate"] >= 75
    assert agent.q.shape == (7, 7, 4)
    agent.reset_demo()
    visited = [agent.demo_pos]
    result = {}
    for _ in range(40):
        result = agent.step_demo()
        visited.append(agent.demo_pos)
        if result["done"]:
            break
    assert result["done"]
    assert tuple(result["agent"]) == COIN
    assert GHOST not in visited


def test_sem_medo_do_fantasma_atravessa_o_atalho():
    agent = PacManQLearner()
    agent.rewards.ghost = False
    agent.train_episodes(300)
    agent.reset_demo()
    visited = [agent.demo_pos]
    result = {}
    for _ in range(40):
        result = agent.step_demo()
        visited.append(agent.demo_pos)
        if result["done"]:
            break
    assert result["done"]
    assert tuple(result["agent"]) == COIN
    assert GHOST in visited


def test_sem_recompensa_pela_moeda_o_agente_passeia():
    agent = PacManQLearner()
    agent.rewards = RewardConfig(
        coin=False, ghost=True, step_cost=True, wander=True, wall_penalty=True
    )
    agent.train_episodes(300)
    assert agent.summary()["win_rate"] == 0
    assert "rumo" in agent.summary()["insight"]
    agent.reset_demo()
    for _ in range(50):
        agent.step_demo()
        assert agent.demo_pos != COIN


def test_reset_zera_episodios_q_table_e_demo():
    agent = PacManQLearner()
    agent.train_episodes(20)
    agent.step_demo()
    agent.reset()
    assert agent.episodes == 0
    assert not agent.q.any()
    assert agent.demo_pos == START
    assert agent.demo_trail == [START]
    assert agent.summary()["win_rate"] == 0


def test_setas_da_politica_so_aparecem_em_celula_treinada():
    agent = PacManQLearner()
    agent.train_episodes(100)
    arrows = agent.policy_grid()
    assert len(arrows) == 7 and all(len(line) == 7 for line in arrows)
    assert all(arrows[0][col] == "" for col in range(7))
    assert arrows[1][1] in ("↑", "↓", "←", "→")


def test_snapshot_traz_o_que_a_tela_desenha():
    agent = PacManQLearner()
    data = agent.snapshot()
    assert data["size"] == 7
    assert data["agent"] == list(START)
    assert data["coin"] == list(COIN)
    assert data["ghost"] == list(GHOST)
    assert len(data["walls"]) == 7
    assert data["trail"] == [list(START)]
    assert data["done"] is False
