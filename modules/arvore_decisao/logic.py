"""
Árvore de decisão CART (Gini) em numpy puro e os datasets didáticos do módulo.

Sem Qt: o controller só usa estas funções e os testes rodam direto. As árvores
são pequenas (centenas de exemplos), então testar cada limiar é barato.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import count
from typing import NamedTuple

import numpy as np


@dataclass
class TreeNode:
    node_id: int
    depth: int
    prediction: int
    counts: list[int]
    feature: int = -1
    threshold: float = 0.0
    left: TreeNode | None = None
    right: TreeNode | None = None

    @property
    def is_leaf(self) -> bool:
        return self.left is None or self.right is None


class Dataset(NamedTuple):
    X_train: np.ndarray
    y_train: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    feature_names: list[str]
    feature_units: list[str]
    class_names: list[str]


def fit_tree(X, y, max_depth: int = 4, min_samples_leaf: int = 1) -> TreeNode:
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    n_classes = int(y.max()) + 1
    return _grow(X, y, n_classes, 0, max_depth, max(1, min_samples_leaf), count())


def _grow(X, y, n_classes, depth, max_depth, min_leaf, ids) -> TreeNode:
    prediction, counts = _vote(y, n_classes)
    node = TreeNode(next(ids), depth, prediction, counts)
    if depth >= max_depth or len(y) < 2 * min_leaf or counts[prediction] == len(y):
        return node
    split = _best_split(X, y, n_classes, min_leaf)
    if split is None:
        return node
    node.feature, node.threshold = split
    left = X[:, node.feature] <= node.threshold
    node.left = _grow(X[left], y[left], n_classes, depth + 1, max_depth, min_leaf, ids)
    node.right = _grow(X[~left], y[~left], n_classes, depth + 1, max_depth, min_leaf, ids)
    return node


def _vote(y, n_classes) -> tuple[int, list[int]]:
    counts = np.bincount(y, minlength=n_classes)
    return int(np.argmax(counts)), counts.tolist()


def _gini(y, n_classes) -> float:
    if len(y) == 0:
        return 0.0
    p = np.bincount(y, minlength=n_classes) / len(y)
    return float(1.0 - np.sum(p * p))


def _best_split(X, y, n_classes, min_leaf) -> tuple[int, float] | None:
    n = len(y)
    best_score, best = np.inf, None
    for feature in range(X.shape[1]):
        values = np.unique(X[:, feature])
        if len(values) < 2:
            continue
        column = X[:, feature]
        for threshold in (values[:-1] + values[1:]) / 2:
            left = column <= threshold
            n_left = int(left.sum())
            if n_left < min_leaf or n - n_left < min_leaf:
                continue
            score = (
                n_left * _gini(y[left], n_classes) + (n - n_left) * _gini(y[~left], n_classes)
            ) / n
            if score < best_score - 1e-12:
                best_score, best = score, (feature, float(threshold))
    return best


def predict_one(node: TreeNode, x) -> tuple[int, list[int]]:
    if node.is_leaf:
        return node.prediction, [node.node_id]
    child = node.left if x[node.feature] <= node.threshold else node.right
    prediction, path = predict_one(child, x)
    return prediction, [node.node_id, *path]


def predict_batch(node: TreeNode, X) -> np.ndarray:
    return np.array([predict_one(node, x)[0] for x in np.asarray(X, dtype=float)])


def leaf_count(node: TreeNode) -> int:
    if node.is_leaf:
        return 1
    return leaf_count(node.left) + leaf_count(node.right)


def tree_to_layout(
    node: TreeNode, feature_names: list[str], class_names: list[str]
) -> tuple[list[dict], list[dict]]:
    total_leaves = leaf_count(node)
    depths = _depths(node)
    max_depth = max(depths.values())
    xs: dict[int, float] = {}
    slot = [0]
    _place_x(node, xs, slot, total_leaves)
    ys = {n: 0.06 + 0.88 * d / max(max_depth, 1) for n, d in depths.items()}
    nodes = [_node_dict(n, xs, ys, feature_names, class_names) for n in _walk(node)]
    edges = []
    for parent in _walk(node):
        if parent.is_leaf:
            continue
        for child, label in ((parent.left, "Sim"), (parent.right, "Não")):
            edges.append(
                {
                    "from": parent.node_id,
                    "to": child.node_id,
                    "label": label,
                    "x1": xs[parent.node_id],
                    "y1": ys[parent.node_id],
                    "x2": xs[child.node_id],
                    "y2": ys[child.node_id],
                }
            )
    return nodes, edges


def _place_x(node, xs, slot, total_leaves):
    if node.is_leaf:
        xs[node.node_id] = 0.06 + 0.88 * (slot[0] + 0.5) / total_leaves
        slot[0] += 1
        return
    _place_x(node.left, xs, slot, total_leaves)
    _place_x(node.right, xs, slot, total_leaves)
    xs[node.node_id] = (xs[node.left.node_id] + xs[node.right.node_id]) / 2


def _walk(node):
    yield node
    if not node.is_leaf:
        yield from _walk(node.left)
        yield from _walk(node.right)


def _depths(node, depth=0) -> dict[int, int]:
    result = {node.node_id: depth}
    if not node.is_leaf:
        result.update(_depths(node.left, depth + 1))
        result.update(_depths(node.right, depth + 1))
    return result


def _node_dict(node, xs, ys, feature_names, class_names) -> dict:
    total = sum(node.counts)
    if node.is_leaf:
        return {
            "id": node.node_id,
            "x": round(xs[node.node_id], 4),
            "y": round(ys[node.node_id], 4),
            "kind": "leaf",
            "classIndex": node.prediction,
            "label": class_names[node.prediction],
            "detail": _examples(total),
        }
    return {
        "id": node.node_id,
        "x": round(xs[node.node_id], 4),
        "y": round(ys[node.node_id], 4),
        "kind": "decision",
        "classIndex": -1,
        "label": f"{feature_names[node.feature]} ≤ {node.threshold:g}?",
        "detail": _examples(total),
    }


def _examples(total: int) -> str:
    return "1 exemplo" if total == 1 else f"{total} exemplos"


def diagnose_fit(train_acc: float, test_acc: float, leaves: int) -> tuple[str, str]:
    gap = train_acc - test_acc
    if train_acc >= 0.9 and (gap >= 0.06 or (gap >= 0.03 and leaves >= 18)):
        return (
            "Overfitting ⚠",
            "A árvore decorou os exemplos do treino (incluindo os ruidosos) e criou "
            "regras enormes. Ela vai pior em exemplos novos: diminua a profundidade "
            "ou aumente o mínimo por folha.",
        )
    if test_acc < 0.75 or train_acc < 0.8:
        return (
            "Subajuste",
            "A árvore é simples demais: ainda não separa as classes nem no treino. "
            "Aumente a profundidade ou diminua o mínimo por folha.",
        )
    return (
        "Equilibrada ✓",
        "Bom equilíbrio: as regras separam bem o treino e continuam funcionando em "
        "exemplos novos do teste.",
    )


_ANIMAL_CLASSES = ["Cachorro", "Gato", "Elefante"]
_FRUIT_CLASSES = ["Maçã", "Banana", "Melancia"]

_ANIMAL_CENTERS = [
    (18.0, 45.0, 8.0, 25.0),
    (4.5, 25.0, 5.0, 22.0),
    (4000.0, 280.0, 80.0, 120.0),
]
_ANIMAL_SPREADS = [
    (4.0, 8.0, 2.0, 6.0),
    (1.0, 3.0, 1.2, 5.0),
    (600.0, 25.0, 15.0, 15.0),
]
_FRUIT_CENTERS = [
    (180.0, 7.5, 7.5, 7.5),
    (120.0, 18.0, 8.5, 4.0),
    (5000.0, 30.0, 6.5, 25.0),
]
_FRUIT_SPREADS = [
    (25.0, 1.0, 0.8, 0.8),
    (20.0, 2.5, 0.9, 0.6),
    (900.0, 4.0, 0.9, 3.0),
]


def get_dataset(name: str) -> Dataset:
    if name == "animais":
        return _build(
            _ANIMAL_CENTERS,
            _ANIMAL_SPREADS,
            ["Peso", "Altura", "Orelhas", "Cauda"],
            ["kg", "cm", "cm", "cm"],
            _ANIMAL_CLASSES,
            seed=7,
        )
    if name == "frutas":
        return _build(
            _FRUIT_CENTERS,
            _FRUIT_SPREADS,
            ["Peso", "Comprimento", "Doçura", "Largura"],
            ["g", "cm", "1–10", "cm"],
            _FRUIT_CLASSES,
            seed=11,
        )
    raise ValueError(f"Dataset desconhecido: {name}")


def _build(centers, spreads, feature_names, feature_units, class_names, seed) -> Dataset:
    rng = np.random.default_rng(seed)
    train = [_draw(rng, c, s, 40) for c, s in zip(centers, spreads)]
    test = [_draw(rng, c, s, 20) for c, s in zip(centers, spreads)]
    X_train = np.vstack(train)
    y_train = np.repeat(np.arange(len(centers)), 40)
    X_test = np.vstack(test)
    y_test = np.repeat(np.arange(len(centers)), 20)
    y_train = _add_label_noise(rng, y_train, len(centers))
    return Dataset(X_train, y_train, X_test, y_test, feature_names, feature_units, class_names)


def _draw(rng, center, spread, n) -> np.ndarray:
    values = rng.normal(center, spread, size=(n, len(center)))
    return np.round(np.maximum(values, 0.1), 1)


def _add_label_noise(rng, y, n_classes) -> np.ndarray:
    y = y.copy()
    noisy = rng.choice(len(y), size=round(len(y) * 0.12), replace=False)
    for index in noisy:
        y[index] = (y[index] + int(rng.integers(1, n_classes))) % n_classes
    return y
