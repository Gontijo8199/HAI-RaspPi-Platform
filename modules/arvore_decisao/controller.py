"""
Estado e ações da tela "Árvores de Decisão" (Page.qml só lê e chama isto).

A cada mudança de dataset, profundidade ou mínimo por folha a árvore é reajustada
e a tela recebe as métricas e o layout já prontos para desenhar.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from PySide6.QtCore import Property, QObject, Signal, Slot

from modules.arvore_decisao.logic import (
    TreeNode,
    diagnose_fit,
    fit_tree,
    get_dataset,
    leaf_count,
    predict_batch,
    predict_one,
    tree_to_layout,
)

_DATASETS = ("animais", "frutas")
_DEPTH_RANGE = (1, 8)
_LEAF_RANGE = (1, 12)


class DecisionTreeController(QObject):
    changed = Signal()

    def __init__(self, title: str, go_back: Callable[[], None]):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._closed = False
        self._rng = np.random.default_rng()
        self._data = get_dataset("animais")
        self._dataset = "animais"
        self._max_depth = 3
        self._min_leaf = 1
        self._train_acc = 0.0
        self._test_acc = 0.0
        self._leaves = 0
        self._diagnosis = ""
        self._explanation = ""
        self._kind = "balanced"
        self._nodes: list[dict] = []
        self._edges: list[dict] = []
        self._sample_index: int | None = None
        self._sample_summary = "Toque em Sortear exemplo para testar um caso novo."
        self._sample_prediction = ""
        self._sample_actual = ""
        self._sample_correct = False
        self._path: list[int] = []
        self._refit()

    def _get_title(self) -> str:
        return self._title

    def _get_dataset(self) -> str:
        return self._dataset

    def _get_max_depth(self) -> int:
        return self._max_depth

    def _get_min_leaf(self) -> int:
        return self._min_leaf

    def _get_train_acc(self) -> float:
        return self._train_acc

    def _get_test_acc(self) -> float:
        return self._test_acc

    def _get_leaves(self) -> int:
        return self._leaves

    def _get_diagnosis(self) -> str:
        return self._diagnosis

    def _get_explanation(self) -> str:
        return self._explanation

    def _get_kind(self) -> str:
        return self._kind

    def _get_nodes(self) -> list[dict]:
        return self._nodes

    def _get_edges(self) -> list[dict]:
        return self._edges

    def _get_sample_summary(self) -> str:
        return self._sample_summary

    def _get_sample_prediction(self) -> str:
        return self._sample_prediction

    def _get_sample_actual(self) -> str:
        return self._sample_actual

    def _get_sample_correct(self) -> bool:
        return self._sample_correct

    def _get_path(self) -> list[int]:
        return self._path

    title = Property(str, _get_title, constant=True)
    datasetName = Property(str, _get_dataset, notify=changed)
    maxDepth = Property(int, _get_max_depth, notify=changed)
    minSamplesLeaf = Property(int, _get_min_leaf, notify=changed)
    trainAccuracy = Property(float, _get_train_acc, notify=changed)
    testAccuracy = Property(float, _get_test_acc, notify=changed)
    leafCount = Property(int, _get_leaves, notify=changed)
    diagnosis = Property(str, _get_diagnosis, notify=changed)
    explanation = Property(str, _get_explanation, notify=changed)
    diagnosisKind = Property(str, _get_kind, notify=changed)
    nodes = Property("QVariantList", _get_nodes, notify=changed)
    edges = Property("QVariantList", _get_edges, notify=changed)
    sampleSummary = Property(str, _get_sample_summary, notify=changed)
    samplePrediction = Property(str, _get_sample_prediction, notify=changed)
    sampleActual = Property(str, _get_sample_actual, notify=changed)
    sampleCorrect = Property(bool, _get_sample_correct, notify=changed)
    highlightedPath = Property("QVariantList", _get_path, notify=changed)

    @Slot(str)
    def setDataset(self, name: str) -> None:
        if self._closed or name not in _DATASETS or name == self._dataset:
            return
        self._data = get_dataset(name)
        self._dataset = name
        self._sample_index = None
        self._sample_summary = "Toque em Sortear exemplo para testar um caso novo."
        self._sample_prediction = ""
        self._sample_actual = ""
        self._sample_correct = False
        self._path = []
        self._refit()

    @Slot()
    def increaseDepth(self) -> None:
        self.setMaxDepth(self._max_depth + 1)

    @Slot()
    def decreaseDepth(self) -> None:
        self.setMaxDepth(self._max_depth - 1)

    @Slot()
    def increaseMinLeaf(self) -> None:
        self.setMinSamplesLeaf(self._min_leaf + 1)

    @Slot()
    def decreaseMinLeaf(self) -> None:
        self.setMinSamplesLeaf(self._min_leaf - 1)

    @Slot(int)
    def setMaxDepth(self, depth: int) -> None:
        depth = _clamp(depth, _DEPTH_RANGE)
        if self._closed or depth == self._max_depth:
            return
        self._max_depth = depth
        self._refit()

    @Slot(int)
    def setMinSamplesLeaf(self, count: int) -> None:
        count = _clamp(count, _LEAF_RANGE)
        if self._closed or count == self._min_leaf:
            return
        self._min_leaf = count
        self._refit()

    @Slot()
    def testRandomSample(self) -> None:
        if self._closed:
            return
        self._sample_index = int(self._rng.integers(len(self._data.X_test)))
        self._refit()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        self._closed = True

    def _refit(self) -> None:
        data = self._data
        tree = fit_tree(data.X_train, data.y_train, self._max_depth, self._min_leaf)
        train = predict_batch(tree, data.X_train)
        test = predict_batch(tree, data.X_test)
        self._train_acc = float(np.mean(train == data.y_train))
        self._test_acc = float(np.mean(test == data.y_test))
        self._leaves = leaf_count(tree)
        self._diagnosis, self._explanation = diagnose_fit(
            self._train_acc, self._test_acc, self._leaves
        )
        self._kind = _kind_of(self._diagnosis)
        feature_names = [
            f"{name} ({unit})" for name, unit in zip(data.feature_names, data.feature_units)
        ]
        self._nodes, self._edges = tree_to_layout(tree, feature_names, data.class_names)
        self._predict_sample(tree)
        self.changed.emit()

    def _predict_sample(self, tree: TreeNode) -> None:
        if self._sample_index is None:
            return
        x = self._data.X_test[self._sample_index]
        prediction, path = predict_one(tree, x)
        parts = [
            _describe_value(name, value, unit)
            for name, value, unit in zip(self._data.feature_names, x, self._data.feature_units)
        ]
        self._sample_summary = " · ".join(parts)
        self._sample_prediction = self._data.class_names[prediction]
        self._sample_actual = self._data.class_names[int(self._data.y_test[self._sample_index])]
        self._sample_correct = self._sample_prediction == self._sample_actual
        self._path = path


def _describe_value(name: str, value: float, unit: str) -> str:
    if "-" in unit or "–" in unit:
        return f"{name} {value:g} ({unit})"
    return f"{name} {value:g} {unit}"


def _clamp(value: int, limits: tuple[int, int]) -> int:
    return max(limits[0], min(limits[1], value))


def _kind_of(diagnosis: str) -> str:
    if diagnosis.startswith("Subajuste"):
        return "under"
    if diagnosis.startswith("Overfitting"):
        return "over"
    return "balanced"
