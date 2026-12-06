"""Lógica do módulo Aprendizado por Reforço (logic.py): Q-Learning sem Qt."""

from collections import deque

from modules.reinforcement_learning.logic import (
    ACTIONS,
    COINS,
    COLS,
    GHOST_ROUTES,
    HARD_COINS,
    HARD_COLS,
    HARD_PATROL,
    HARD_ROWS,
    HARD_START,
    ROWS,
    START,
    PacManQLearner,
    RewardConfig,
    is_wall,
)

GHOST_CELLS = {cell for route in GHOST_ROUTES for cell in route}


def hard_reachable(avoid=frozenset()):
    agent = PacManQLearner("hard")
    walls = agent.maze.walls
    seen = {HARD_START}
    queue = deque([HARD_START])
    while queue:
        row, col = queue.popleft()
        for dr, dc in ACTIONS:
            cell = (row + dr, col + dc)
            if cell in seen or walls[cell[0]][cell[1]] or cell in avoid:
                continue
            seen.add(cell)
            queue.append(cell)
    return seen


def shortest_path(target, avoid_ghost=False):
    previous = {START: None}
    queue = deque([START])
    while queue:
        cell = queue.popleft()
        if cell == target:
            path = []
            while cell is not None:
                path.append(cell)
                cell = previous[cell]
            return path[::-1]
        for dr, dc in ACTIONS:
            neighbor = (cell[0] + dr, cell[1] + dc)
            if neighbor in previous or is_wall(*neighbor):
                continue
            if avoid_ghost and neighbor in GHOST_CELLS:
                continue
            previous[neighbor] = cell
            queue.append(neighbor)
    return []


def collect_demo(agent, limit=80):
    agent.reset_demo()
    visited = [agent.demo_pos]
    result = {}
    for _ in range(limit):
        result = agent.step_demo()
        visited.append(agent.demo_pos)
        if result["done"]:
            break
    return result, visited


def test_labirinto_tem_inicio_moedas_e_fantasmas_livres():
    assert ROWS == 7 and COLS == 9
    assert not is_wall(*START)
    assert all(not is_wall(*coin) for coin in COINS)
    assert all(not is_wall(*cell) for cell in GHOST_CELLS)
    assert START not in COINS
    assert START not in GHOST_CELLS


def test_fantasma_esta_num_atalho_mais_curto_que_o_desvio_seguro():
    target = COINS[0]
    free = shortest_path(target, avoid_ghost=False)
    safe = shortest_path(target, avoid_ghost=True)
    assert free and safe
    assert GHOST_ROUTES[0][0] in free
    assert GHOST_ROUTES[0][0] not in safe
    assert len(free) < len(safe)


def test_colisao_com_fantasma_encerra_o_episodio_com_penalidade():
    agent = PacManQLearner()
    reward, row, col, mask, done, success, event = agent._move(1, 3, 0, 3, 0)
    assert done and not success and event == "ghost"
    assert (row, col) == GHOST_ROUTES[0][0]
    assert mask == 0
    assert reward <= -30


def test_colisao_com_fantasma_nao_conta_como_sucesso():
    agent = PacManQLearner()
    result = agent._move(1, 3, 0, 3, 0)
    assert result[5] is False
    assert result[6] == "ghost"


def test_cinquenta_episodios_ainda_erram_e_duzentos_ja_aprendem():
    agent = PacManQLearner()
    agent.train_episodes(50)
    first = agent.summary()
    assert 30 <= first["win_rate"] <= 75
    assert first["ghost_deaths"] > 0
    agent.train_episodes(150)
    second = agent.summary()
    assert second["episodes"] == 200
    assert second["win_rate"] >= 85
    agent.train_episodes(300)
    third = agent.summary()
    assert third["episodes"] == 500
    assert third["win_rate"] >= 85


def test_configuracao_padrao_aprende_a_pegar_as_moedas_desviando():
    agent = PacManQLearner()
    agent.train_episodes(300)
    summary = agent.summary()
    assert summary["episodes"] == 300
    assert summary["win_rate"] >= 75
    assert agent.q.shape == (7, 9, 8, 4)
    result, visited = collect_demo(agent)
    assert result["done"] and result["event"] == "win"
    assert result["collected_count"] == 3
    assert not GHOST_CELLS.intersection(visited)


def test_sem_medo_do_fantasma_atravessa_o_atalho():
    agent = PacManQLearner()
    agent.rewards.ghost = False
    agent.train_episodes(300)
    result, visited = collect_demo(agent)
    assert result["done"] and result["event"] == "win"
    assert GHOST_ROUTES[0][0] in visited


def test_sem_recompensa_pela_moeda_o_agente_passeia():
    agent = PacManQLearner()
    agent.rewards = RewardConfig(
        coin=False, ghost=True, step_cost=True, wander=True, wall_penalty=True
    )
    agent.train_episodes(300)
    assert agent.summary()["win_rate"] == 0
    assert "rumo" in agent.summary()["insight"]
    for _ in range(100):
        agent.step_demo()
        assert agent.demo_event != "win"
        assert agent.snapshot()["collected_count"] == 0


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
    assert len(arrows) == ROWS and all(len(line) == COLS for line in arrows)
    assert all(arrows[0][col] == "" for col in range(COLS))
    assert arrows[1][1] in ("↑", "↓", "←", "→")


def test_snapshot_traz_o_que_a_tela_desenha():
    agent = PacManQLearner()
    data = agent.snapshot()
    assert data["rows"] == 7 and data["cols"] == 9
    assert data["agent"] == list(START)
    assert len(data["coins"]) == 3 and len(data["collected"]) == 0
    assert len(data["ghosts"]) == 2
    assert len(data["walls"]) == 7
    assert data["trail"] == [list(START)]
    assert data["done"] is False
    assert data["total_coins"] == 3
    assert data["collected_count"] == 0


def test_fantasma_de_patrulha_muda_de_casa():
    agent = PacManQLearner()
    before = agent.snapshot()["ghosts"][1]
    agent.step_demo()
    after = agent.snapshot()["ghosts"][1]
    assert before != after


def test_modo_dificil_tem_labirinto_maior_mais_moedas_e_fantasmas():
    agent = PacManQLearner("hard")
    data = agent.snapshot()
    assert (HARD_ROWS, HARD_COLS) == (10, 13)
    assert data["rows"] == HARD_ROWS and data["cols"] == HARD_COLS
    assert HARD_ROWS > ROWS and HARD_COLS > COLS
    assert HARD_START not in HARD_COINS
    assert len(HARD_COINS) == 4 > len(COINS)
    assert all(not agent.maze.walls[row][col] for row, col in HARD_COINS)
    assert len(data["ghosts"]) == 3
    assert data["ghostKinds"] == ["red", "red", "purple"]
    assert data["total_coins"] == 4


def test_mapa_dificil_tem_caminho_seguro_para_todas_as_moedas():
    agent = PacManQLearner("hard")
    blocked = {cell for route in agent.maze.ghost_routes for cell in route}
    reachable = hard_reachable(blocked)
    assert all(coin in reachable for coin in HARD_COINS)


def test_fantasma_roxo_dificil_e_deterministico_e_percorre_muito():
    first = PacManQLearner("hard")
    second = PacManQLearner("hard")
    route = first.maze.ghost_routes[-1]
    assert route == HARD_PATROL == second.maze.ghost_routes[-1]
    assert len(route) > 12
    positions = [first.ghost_positions(step)[-1] for step in range(len(route))]
    assert len(set(positions)) > 3
    for step in range(len(route) * 2):
        assert first.ghost_positions(step) == second.ghost_positions(step)
        assert first.ghost_positions(step) == first.ghost_positions(step + len(route))
    for cell, neighbor in zip(route, route[1:] + route[:1]):
        assert abs(cell[0] - neighbor[0]) + abs(cell[1] - neighbor[1]) == 1
    first.reset_demo()
    second.reset_demo()
    assert first.snapshot()["ghosts"] == second.snapshot()["ghosts"]


def test_colisao_com_fantasma_mata_na_hora_no_modo_dificil():
    agent = PacManQLearner("hard")
    reward, row, col, mask, done, success, event = agent._move(*HARD_START, 0, 0, 0)
    assert (row, col) == (3, 6)
    assert done and not success and event == "ghost"
    assert mask == 0 and reward <= -30
    reward, row, col, mask, done, success, event = agent._move(1, 2, 0, 2, 0)
    assert (row, col) == agent.ghost_positions(0)[-1]
    assert done and not success and event == "ghost"


def test_modo_dificil_sai_de_zero_e_aprende_a_vencer_depois_de_muito_treino():
    agent = PacManQLearner("hard")
    assert agent.episodes == 0
    assert agent.summary()["win_rate"] == 0
    agent.train_episodes(50)
    assert agent.summary()["win_rate"] <= 25
    agent.train_episodes(650)
    assert agent.summary()["win_rate"] >= 60
    agent.train_episodes(500)
    assert agent.episodes == 1200
    assert agent.summary()["win_rate"] >= 55
    agent.epsilon = 0.05
    agent.train_episodes(20)
    assert agent.summary()["win_rate"] >= 90
    assert agent.q.shape == (10, 13, 16, 4)
