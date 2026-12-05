"""Controller do módulo Árvores de Decisão: estado, limites e fechamento."""

from modules.arvore_decisao.controller import DecisionTreeController


def make():
    calls = []
    controller = DecisionTreeController("Árvores de Decisão", lambda: calls.append(1))
    return controller, calls


def test_estado_inicial_equilibrado():
    c, _ = make()
    assert c.title == "Árvores de Decisão"
    assert c.datasetName == "animais"
    assert c.maxDepth == 3 and c.minSamplesLeaf == 1
    assert c.trainAccuracy > 0.85
    assert c.testAccuracy > 0.9
    assert c.leafCount >= 3
    assert c.diagnosis.startswith("Equilibrada")
    assert c.diagnosisKind == "balanced"
    assert c.nodes and c.edges
    assert c.highlightedPath == []
    c.close()


def test_troca_de_dataset_reinicia_o_exemplo():
    c, _ = make()
    c.testRandomSample()
    assert c.highlightedPath and c.samplePrediction in ("Cachorro", "Gato", "Elefante")
    assert c.sampleActual in ("Cachorro", "Gato", "Elefante")
    assert c.sampleCorrect == (c.samplePrediction == c.sampleActual)
    c.setDataset("frutas")
    assert c.datasetName == "frutas"
    assert c.highlightedPath == []
    assert c.samplePrediction == ""
    c.testRandomSample()
    assert c.samplePrediction in ("Maçã", "Banana", "Melancia")
    assert "g" in c.sampleSummary
    assert "(1–10)" in c.sampleSummary
    c.setDataset("carros")
    assert c.datasetName == "frutas"
    c.close()


def test_profundidade_um_subajusta_e_oito_overfita():
    c, _ = make()
    c.setMaxDepth(1)
    assert c.maxDepth == 1
    assert c.diagnosis.startswith("Subajuste")
    assert c.diagnosisKind == "under"
    assert c.leafCount == 2
    c.setMaxDepth(99)
    assert c.maxDepth == 8
    assert c.diagnosis.startswith("Overfitting")
    assert c.diagnosisKind == "over"
    assert c.trainAccuracy > c.testAccuracy
    c.setMaxDepth(-3)
    assert c.maxDepth == 1
    c.close()


def test_minimo_por_folha_respeita_os_limites():
    c, _ = make()
    c.setMinSamplesLeaf(0)
    assert c.minSamplesLeaf == 1
    c.setMinSamplesLeaf(12)
    assert c.minSamplesLeaf == 12
    c.setMinSamplesLeaf(40)
    assert c.minSamplesLeaf == 12
    assert c.leafCount <= 8
    c.close()


def test_slots_de_aumentar_e_diminuir_parametros():
    c, _ = make()
    c.increaseDepth()
    assert c.maxDepth == 4
    c.decreaseDepth()
    assert c.maxDepth == 3
    for _ in range(10):
        c.decreaseDepth()
    assert c.maxDepth == 1
    for _ in range(10):
        c.increaseDepth()
    assert c.maxDepth == 8
    c.increaseMinLeaf()
    assert c.minSamplesLeaf == 2
    c.decreaseMinLeaf()
    assert c.minSamplesLeaf == 1
    c.decreaseMinLeaf()
    assert c.minSamplesLeaf == 1
    c.close()


def test_sortear_exemplo_destaca_caminho_valido():
    c, _ = make()
    c.testRandomSample()
    assert c.highlightedPath[0] == c.nodes[0]["id"]
    node_ids = {node["id"] for node in c.nodes}
    assert set(c.highlightedPath) <= node_ids
    assert c.sampleSummary
    assert c.samplePrediction
    c.close()


def test_voltar_e_chamar_depois_de_fechar_e_ignorado():
    c, calls = make()
    c.back()
    assert calls == [1]
    c.close()
    c.back()
    assert calls == [1]
    summary = c.sampleSummary
    c.testRandomSample()
    assert c.sampleSummary == summary and c.highlightedPath == []
    c.setDataset("frutas")
    c.setMaxDepth(8)
    c.setMinSamplesLeaf(12)
    assert c.datasetName == "animais"
    assert c.maxDepth == 3 and c.minSamplesLeaf == 1
