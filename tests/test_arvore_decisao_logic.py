"""Lógica do módulo Árvores de Decisão (CART, datasets e layout), sem Qt."""

import numpy as np
import pytest

from modules.arvore_decisao.logic import (
    diagnose_fit,
    fit_tree,
    get_dataset,
    leaf_count,
    predict_batch,
    predict_one,
    tree_to_layout,
)


def accuracy(tree, X, y):
    return float(np.mean(predict_batch(tree, X) == y))


@pytest.mark.parametrize("name", ["animais", "frutas"])
def test_profundidade_um_subajusta_e_profundidade_tres_equilibra(name):
    data = get_dataset(name)
    shallow = fit_tree(data.X_train, data.y_train, 1, 1)
    balanced = fit_tree(data.X_train, data.y_train, 3, 1)
    assert accuracy(shallow, data.X_test, data.y_test) < accuracy(
        balanced, data.X_test, data.y_test
    )
    assert accuracy(balanced, data.X_test, data.y_test) > 0.9


@pytest.mark.parametrize("name", ["animais", "frutas"])
def test_arvore_profunda_decora_o_treino_e_piora_no_teste(name):
    data = get_dataset(name)
    deep = fit_tree(data.X_train, data.y_train, 8, 1)
    balanced = fit_tree(data.X_train, data.y_train, 3, 1)
    train_acc = accuracy(deep, data.X_train, data.y_train)
    test_acc = accuracy(deep, data.X_test, data.y_test)
    assert train_acc > 0.97
    assert train_acc > test_acc + 0.05
    assert leaf_count(deep) > leaf_count(balanced)


def test_datasets_sao_deterministicos():
    first = get_dataset("animais")
    second = get_dataset("animais")
    assert np.array_equal(first.X_train, second.X_train)
    assert np.array_equal(first.y_test, second.y_test)
    assert first.feature_names == second.feature_names
    X_train, y_train, X_test, y_test, names, units, classes = get_dataset("frutas")
    assert X_train.shape == (120, 4) and y_train.shape == (120,)
    assert X_test.shape == (60, 4) and y_test.shape == (60,)
    assert len(names) == len(units) == 4 and len(classes) == 3


def test_dataset_desconhecido_e_recusado():
    with pytest.raises(ValueError):
        get_dataset("carros")


def test_folha_unica_usa_singular_no_contador():
    tree = fit_tree([[3.0]], [0], 4, 1)
    nodes, edges = tree_to_layout(tree, ["Peso"], ["Gato"])
    assert edges == []
    assert nodes[0]["detail"] == "1 exemplo"


def test_layout_tem_coordenadas_validas_e_sem_sobreposicao():
    data = get_dataset("animais")
    tree = fit_tree(data.X_train, data.y_train, 8, 1)
    nodes, edges = tree_to_layout(tree, data.feature_names, data.class_names)
    assert len(nodes) == len(edges) + 1
    positions = set()
    for node in nodes:
        assert 0.0 <= node["x"] <= 1.0
        assert 0.0 <= node["y"] <= 1.0
        assert node["label"]
        positions.add((node["x"], node["y"]))
    assert len(positions) == len(nodes)
    ids = {node["id"] for node in nodes}
    for edge in edges:
        assert edge["from"] in ids and edge["to"] in ids
        assert edge["label"] in ("Sim", "Não")


def test_predict_one_devolve_caminho_da_raiz_ate_a_folha():
    data = get_dataset("frutas")
    tree = fit_tree(data.X_train, data.y_train, 4, 1)
    node_list, edges = tree_to_layout(tree, data.feature_names, data.class_names)
    nodes = {node["id"]: node for node in node_list}
    links = {(edge["from"], edge["to"]) for edge in edges}
    for x in data.X_test[:10]:
        prediction, path = predict_one(tree, x)
        assert path[0] == tree.node_id
        assert nodes[path[-1]]["kind"] == "leaf"
        assert nodes[path[-1]]["classIndex"] == prediction
        assert all(link in links for link in zip(path, path[1:]))


@pytest.mark.parametrize(
    ("train_acc", "test_acc", "leaves", "fragment"),
    [
        (0.66, 0.66, 2, "Subajuste"),
        (0.92, 0.93, 7, "Equilibrada"),
        (1.0, 0.80, 30, "Overfitting"),
    ],
)
def test_diagnose_fit(train_acc, test_acc, leaves, fragment):
    label, explanation = diagnose_fit(train_acc, test_acc, leaves)
    assert label.startswith(fragment)
    assert explanation
