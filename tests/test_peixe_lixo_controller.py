"""Controller do Peixe ou Lixo sem QML: rótulos, treino, resultados e ciclo."""

from modules.peixe_lixo.controller import FishTrashController
from modules.peixe_lixo.logic import FISH


def make(calls=None, min_interval_s=0.0):
    calls = [] if calls is None else calls
    return FishTrashController(
        "Peixe ou Lixo", lambda: calls.append(1), min_interval_s=min_interval_s
    )


def label_current(controller):
    if controller.currentItem["kind"].startswith("fish"):
        controller.labelFish()
    else:
        controller.labelTrash()


def label(controller, count):
    for _ in range(count):
        label_current(controller)


def test_fluxo_completo():
    c = make()
    assert c.phase == "label"
    assert c.labeledCount == 0 and c.fishCount == 0 and c.trashCount == 0
    assert c.counterText == "Rotulados: 0 (0 peixes · 0 lixos)"
    assert not c.canTrain and "pelo menos" in c.trainHint
    assert c.currentItem["kind"].startswith("fish")
    assert isinstance(c.currentItem["fin"], bool)
    assert c.currentItem["stripes"] in (True, False)
    assert len(c.queue) == 4

    c.train()
    assert c.error and "pelo menos" in c.status and c.phase == "label"

    label(c, 14)
    assert c.labeledCount == 14
    assert c.fishCount + c.trashCount == 14
    assert c.counterText.startswith("Rotulados: 14 (") and c.counterText.endswith(")")
    assert c.canTrain and not c.error

    c.train()
    assert c.phase == "results"
    assert c.results.rowCount() == 16
    assert c.accuracyText.startswith("Acertou ")
    assert " de 16 " in c.accuracyText and c.accuracyText.endswith("%)")
    assert c.insightText
    assert c.correctCount + c.wrongCount == c.totalCount == 16
    assert c.correctCount >= 10
    rows = c.results.rows
    assert all(row["predicted"] in ("Peixe", "Lixo") for row in rows)
    assert all(row["badge"] in ("✓ Acertou", "✕ Errou") for row in rows)
    assert all(row["confidenceText"].endswith("%") for row in rows)
    assert all(isinstance(row["fin"], bool) for row in rows)
    assert sum(row["correct"] for row in rows) == c.correctCount

    count_before = c.labeledCount
    c.classifyMore()
    assert c.phase == "label"
    assert c.labeledCount == count_before
    assert c.results.rowCount() == 0
    assert c.accuracyText == "" and c.insightText == ""
    assert c.correctCount == 0 and c.wrongCount == 0 and c.totalCount == 0
    assert c.hasItem

    label_current(c)
    assert c.labeledCount == count_before + 1
    c.train()
    assert c.phase == "results" and c.results.rowCount() == 16

    c.reset()
    assert c.phase == "label"
    assert c.labeledCount == 0 and not c.canTrain
    assert c.results.rowCount() == 0
    assert c.accuracyText == "" and c.insightText == "" and c.status == ""


def test_uma_classe_so_nao_libera_o_treino():
    c = make()
    c.labelFish()
    assert c.labeledCount == 1 and not c.canTrain
    assert c.counterText == "Rotulados: 1 (1 peixe · 0 lixos)"
    c.train()
    assert c.error and c.phase == "label" and "pelo menos" in c.status


def test_um_de_cada_libera_mas_mostra_aviso():
    c = make()
    c.labelFish()
    label_current(c)
    assert c.labeledCount == 2
    assert c.canTrain
    assert "Poucos" in c.trainHint


def test_quatro_rotulos_ficam_entre_50_e_72_por_cento():
    c = make()
    label(c, 4)
    c.train()
    assert c.phase == "results"
    assert 0.5 <= c.correctCount / c.totalCount <= 0.72


def test_duplo_toque_imediato_conta_um_rotulo():
    c = make(min_interval_s=0.25)
    c.labelFish()
    c.labelFish()
    c.labelTrash()
    assert c.labeledCount == 1


def test_rotulos_invertidos_mostram_o_aviso_pedagogico():
    c = make()
    for _ in range(30):
        if c.currentItem["kind"].startswith("fish"):
            c.labelTrash()
        else:
            c.labelFish()
    c.train()
    assert c.phase == "results"
    assert "ao contrário" in c.insightText
    assert sum(row["correct"] for row in c.results.rows) <= 2


def test_back_e_chamadas_depois_de_fechar():
    calls = []
    c = make(calls)
    c.back()
    assert calls == [1]

    c.close()
    label_current(c)
    c.train()
    c.classifyMore()
    c.reset()
    c.back()
    assert c.labeledCount == 0
    assert c.phase == "label"
    assert calls == [1]
