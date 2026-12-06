"""Controller da tela Aprendizado por Reforço, sem QML."""

from modules.reinforcement_learning.controller import RLController


def make():
    return RLController("Aprendizado por Reforço", lambda: None)


def test_treinar_atualiza_episodios_e_estatisticas():
    c = make()
    assert c.episodes == 0
    c.trainEpisodes(50)
    assert c.episodes == 50
    assert 30 <= c.winRate <= 75
    assert c.ghostDeaths > 0
    assert c.insight
    c.close()


def test_duzentos_episodios_aprendem_de_verdade():
    c = make()
    c.trainEpisodes(200)
    assert c.episodes == 200
    assert c.winRate >= 85
    c.close()


def test_passo_avanca_a_demo():
    c = make()
    assert len(c.gridData["trail"]) == 1
    c.stepOnce()
    assert len(c.gridData["trail"]) == 2
    c.close()


def test_assistir_liga_e_pausa_o_timer(qapp):
    c = make()
    assert not c.playing
    c.togglePlay()
    assert c.playing
    c.togglePlay()
    assert not c.playing
    c.close()


def test_recompensa_alterna_e_zera_o_treino():
    c = make()
    c.trainEpisodes(10)
    assert c.rewardCoin
    c.toggleReward("coin")
    assert not c.rewardCoin
    assert c.episodes == 0
    assert "Regra alterada" in c.insight
    c.toggleReward("coin")
    assert c.rewardCoin
    c.close()


def test_presets_ligam_as_recompensas_certas():
    c = make()
    c.applyPreset("Só passear (ruim)")
    assert c.rewardWander and not c.rewardCoin
    assert "Regra alterada" in c.insight
    c.applyPreset("Sem medo do fantasma")
    assert not c.rewardGhost and c.rewardCoin and not c.rewardWander
    c.applyPreset("Objetivo ideal")
    assert c.rewardCoin and c.rewardGhost and c.rewardStep and c.rewardWall
    assert not c.rewardWander
    c.close()


def test_epsilon_e_limitado_entre_zero_e_um():
    c = make()
    c.setEpsilon(0.7)
    assert c.epsilon == 0.7
    c.setEpsilon(2.0)
    assert c.epsilon == 1.0
    c.setEpsilon(-1.0)
    assert c.epsilon == 0.0
    c.setEpsilon(float("nan"))
    assert c.epsilon == 0.0
    c.close()


def test_reset_zera_episodios_e_politica():
    c = make()
    c.trainEpisodes(20)
    c.stepOnce()
    c.reset()
    assert c.episodes == 0
    assert len(c.gridData["trail"]) == 1
    assert not any(any(line) for line in c.gridData["arrows"])
    c.close()


def test_grid_data_tem_dois_fantasmas_e_tres_moedas():
    c = make()
    assert c.gridData["rows"] == 7 and c.gridData["cols"] == 9
    assert len(c.gridData["ghosts"]) == 2
    assert len(c.gridData["coins"]) == 3
    assert c.gridData["total_coins"] == 3
    c.close()


def test_setas_alternam_para_a_tela():
    c = make()
    assert not c.showArrows
    c.toggleArrows()
    assert c.showArrows
    c.close()


def test_dificuldade_dificil_usa_mapa_maior_e_reseta_o_treino():
    c = make()
    assert c.difficulty == "normal"
    c.trainEpisodes(10)
    c.setDifficulty("hard")
    assert c.difficulty == "hard"
    assert c.episodes == 0
    assert c.gridData["rows"] == 10 and c.gridData["cols"] == 13
    assert len(c.gridData["coins"]) == 4
    assert len(c.gridData["ghosts"]) == 3
    assert "Difícil" in c.insight
    c.close()


def test_voltar_para_normal_restaura_o_mapa_original_e_reseta():
    c = make()
    c.setDifficulty("hard")
    c.trainEpisodes(10)
    c.setDifficulty("normal")
    assert c.difficulty == "normal"
    assert c.episodes == 0
    assert c.gridData["rows"] == 7 and c.gridData["cols"] == 9
    assert len(c.gridData["coins"]) == 3
    assert len(c.gridData["ghosts"]) == 2
    c.close()


def test_dificuldade_invalida_e_ignorada_e_mesmo_modo_nao_reseta():
    c = make()
    c.setDifficulty("impossivel")
    assert c.difficulty == "normal"
    c.trainEpisodes(10)
    c.setDifficulty("normal")
    assert c.difficulty == "normal"
    assert c.episodes == 10
    c.close()


def test_treino_dificil_aprende_a_vencer_no_controller():
    c = make()
    c.setDifficulty("hard")
    c.trainEpisodes(1200)
    assert c.episodes == 1200
    assert c.winRate >= 55
    c.close()


def test_back_volta_ao_menu_e_close_ignora_slots(qapp):
    calls = []
    c = RLController("Aprendizado", lambda: calls.append(True))
    c.togglePlay()
    c.close()
    assert not c.playing
    c.trainEpisodes(10)
    c.stepOnce()
    c.togglePlay()
    c.toggleArrows()
    c.setEpsilon(0.7)
    c.toggleReward("coin")
    c.applyPreset("Só passear (ruim)")
    c.reset()
    c.back()
    assert c.episodes == 0
    assert not c.playing
    assert not c.showArrows
    assert c.rewardCoin
    assert calls == []
