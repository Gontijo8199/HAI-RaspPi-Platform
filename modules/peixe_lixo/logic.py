"""
Regra do "Peixe ou Lixo": gera figuras oceânicas determinísticas, guarda os
rótulos do aluno e treina um KNN real sobre as características de cada figura.

Sem Qt: a atividade inteira é testada em tests/test_peixe_lixo_logic.py. As
figuras vêm em dois conjuntos fixos (treino e teste); os rótulos escolhidos
pelo aluno são a única supervisão do classificador. As características são as
que o aluno vê na figura (forma, barbatana/cauda, retângulo, cor, tamanho e
contorno), com pesos em que a forma pesa mais que detalhes pequenos.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

FISH = "peixe"
TRASH = "lixo"
LABELS = (FISH, TRASH)

K = 3
FEATURE_WEIGHTS = np.array([1.0, 0.3, 0.3, 1.0, 0.6, 0.3, 0.5])

_FISH_VARIANTS = ("fish_round", "fish_normal", "fish_long")
_FISH_SHAPES = {
    "fish_round": (0.93, 0.05, 0.90),
    "fish_normal": (0.85, 0.12, 0.85),
    "fish_long": (0.62, 0.38, 0.80),
}
_FISH_PALETTES = (
    ("#2f80ed", "#f2c94c", 0.90),
    ("#1f9d8b", "#f2994a", 0.75),
    ("#9b51e0", "#f2c94c", 0.55),
    ("#6fcf97", "#2d9cdb", 0.65),
    ("#2d9cdb", "#ffffff", 0.85),
    ("#f2c94c", "#eb5757", 0.25),
    ("#f2994a", "#ffffff", 0.30),
    ("#eb5757", "#f2c94c", 0.15),
    ("#56ccf2", "#ffffff", 0.85),
)
_TRASH_SHAPES = {
    "bottle": (0.55, 0.72, 0.80, "#7bb7e0", "#2d6a9f", 0.90),
    "can": (0.28, 0.88, 0.92, "#c9ced6", "#8a939f", 0.50),
    "bag": (0.18, 0.45, 0.40, "#d9d9d9", "#7f8c8d", 0.50),
    "tire": (0.92, 0.06, 0.90, "#2f3437", "#4b5358", 0.20),
    "cup": (0.32, 0.62, 0.82, "#e05b4a", "#ffffff", 0.20),
    "boot": (0.24, 0.32, 0.45, "#8b5a2b", "#d9c1a0", 0.30),
}


@dataclass
class OceanItem:
    item_id: int
    kind: str
    true_label: str
    color: str
    accent: str
    scale: float
    features: list[float]


@dataclass
class TestPrediction:
    item: OceanItem
    predicted: str
    confidence: float
    correct: bool


@dataclass
class EvaluationReport:
    accuracy: float
    correct_count: int
    total_count: int
    predictions: list[TestPrediction]
    insight: str
    inverted_labels: bool


def _make_item(item_id: int, kind: str, label: str, rng: random.Random, palette: int) -> OceanItem:
    if label == FISH:
        oval, rect, contour = _FISH_SHAPES[kind]
        color, accent, cool = _FISH_PALETTES[palette % len(_FISH_PALETTES)]
        fin = tail = 1.0
    else:
        oval, rect, contour, color, accent, cool = _TRASH_SHAPES[kind]
        fin = tail = 0.0
    scale = rng.uniform(0.85, 1.15)
    features = [
        oval + rng.uniform(-0.03, 0.03),
        fin,
        tail,
        rect + rng.uniform(-0.03, 0.03),
        cool + rng.uniform(-0.03, 0.03),
        scale,
        contour + rng.uniform(-0.03, 0.03),
    ]
    return OceanItem(item_id, kind, label, color, accent, scale, features)


def build_datasets(seed: int = 42) -> tuple[list[OceanItem], list[OceanItem]]:
    """Conjunto de treino (36 figuras alternando peixe/lixo) e de teste (12)."""
    rng = random.Random(seed)
    trash_kinds = list(_TRASH_SHAPES)
    train: list[OceanItem] = []
    for index in range(36):
        if index % 2 == 0:
            number = index // 2
            kind = _FISH_VARIANTS[number % len(_FISH_VARIANTS)]
            train.append(_make_item(index + 1, kind, FISH, rng, number))
        else:
            number = index // 2
            kind = trash_kinds[number % len(trash_kinds)]
            train.append(_make_item(index + 1, kind, TRASH, rng, 0))
    test: list[OceanItem] = []
    for index in range(6):
        kind = _FISH_VARIANTS[index % len(_FISH_VARIANTS)]
        test.append(_make_item(1001 + index, kind, FISH, rng, index))
        test.append(_make_item(2001 + index, trash_kinds[index], TRASH, rng, 0))
    rng.shuffle(test)
    return train, test


def _insight(accuracy: float, labeled: int, inverted: bool) -> str:
    if inverted:
        return (
            "Você ensinou ao contrário! A IA aprendeu exatamente o que você "
            "rotulou e errou com certeza."
        )
    if labeled < 8:
        return "Com poucos exemplos a IA ainda fica em dúvida. Tente classificar mais figuras!"
    if accuracy >= 0.8:
        return "Com bons exemplos, a IA aprendeu o padrão!"
    return "A IA ainda confunde algumas figuras. Adicione mais exemplos variados e treine de novo."


def _standardize(features: list[list[float]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    matrix = np.array(features, dtype=float)
    mean = matrix.mean(axis=0)
    std = matrix.std(axis=0)
    std[std < 1e-9] = 1.0
    return (matrix - mean) / std, mean, std


def _predict(
    item: OceanItem,
    matrix: np.ndarray,
    labels: np.ndarray,
    mean: np.ndarray,
    std: np.ndarray,
    k: int,
) -> tuple[str, float]:
    vector = (np.array(item.features) - mean) / std
    distances = (((matrix - vector) ** 2) * FEATURE_WEIGHTS).sum(axis=1)
    nearest = np.argsort(distances)[:k]
    neighbor_labels = labels[nearest]
    similarities = 1.0 / (1.0 + distances[nearest])
    similarities *= k / similarities.sum()
    votes: dict[str, float] = {}
    for position, label in enumerate(neighbor_labels):
        votes[str(label)] = votes.get(str(label), 0.0) + float(similarities[position])
    best_weight = max(votes.values())
    tied = [label for label, weight in votes.items() if abs(weight - best_weight) < 1e-12]
    predicted = str(neighbor_labels[0]) if len(tied) > 1 else tied[0]
    return predicted, (best_weight + 0.5) / (k + 1.0)


class FishTrashSession:
    """Rótulos do aluno e a avaliação do classificador sobre o conjunto fixo."""

    def __init__(self, seed: int = 42):
        self._train, self._test = build_datasets(seed)
        self._labels: dict[int, str] = {}
        self._cursor = 0

    @property
    def labeled_count(self) -> int:
        return len(self._labels)

    @property
    def fish_count(self) -> int:
        return sum(1 for label in self._labels.values() if label == FISH)

    @property
    def trash_count(self) -> int:
        return sum(1 for label in self._labels.values() if label == TRASH)

    @property
    def has_item(self) -> bool:
        return self._cursor < len(self._train)

    def current_item(self) -> OceanItem | None:
        return self._train[self._cursor] if self.has_item else None

    def label_current(self, label: str) -> None:
        if label not in LABELS:
            raise ValueError(f"Rótulo inválido: {label!r}")
        item = self.current_item()
        if item is None:
            return
        self._labels[item.item_id] = label
        self._cursor += 1

    def can_train(self) -> tuple[bool, str]:
        if self.fish_count == 0 or self.trash_count == 0:
            return False, "Rotule pelo menos 1 peixe e 1 lixo para treinar a IA."
        return True, "Pronto! Toque em Treinar IA."

    def train_and_evaluate(self) -> EvaluationReport:
        ready, hint = self.can_train()
        if not ready:
            raise ValueError(hint)
        examples = [item for item in self._train if item.item_id in self._labels]
        matrix, mean, std = _standardize([item.features for item in examples])
        labels = np.array([self._labels[item.item_id] for item in examples])
        counts = [int((labels == label).sum()) for label in set(labels)]
        k = min(K, *counts)
        predictions = []
        for item in self._test:
            predicted, confidence = _predict(item, matrix, labels, mean, std, k)
            predictions.append(
                TestPrediction(item, predicted, confidence, predicted == item.true_label)
            )
        correct = sum(prediction.correct for prediction in predictions)
        accuracy = correct / len(predictions)
        mean_confidence = sum(prediction.confidence for prediction in predictions) / len(
            predictions
        )
        inverted = accuracy <= 0.25 and mean_confidence >= 0.6
        report = EvaluationReport(
            accuracy=accuracy,
            correct_count=correct,
            total_count=len(predictions),
            predictions=predictions,
            insight=_insight(accuracy, len(examples), inverted),
            inverted_labels=inverted,
        )
        return report

    def reset(self) -> None:
        self._labels.clear()
        self._cursor = 0
