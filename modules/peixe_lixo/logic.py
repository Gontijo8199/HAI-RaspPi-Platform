"""
Regra do "Peixe ou Lixo": gera um banco grande de figuras oceânicas
determinísticas, separa treino e teste e treina um KNN de verdade apenas com os
rótulos do aluno.

Sem Qt: a atividade inteira é testada em tests/test_peixe_lixo_logic.py. Cada
figura vira um vetor de dez características que a criança enxerga (cor, forma,
proporção, nadadeira, cauda, olho, listras, contorno, tamanho e brilho). Peixes
e lixos compartilham as mesmas cores e alguns formatos, então poucos exemplos
ainda confundem o modelo. Com poucas amostras, uma perturbação determinística
pequena representa a insegurança da IA; conforme o aluno rotula mais figuras
variadas, a previsão fica mais estável e a acurácia sobe.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

FISH = "peixe"
TRASH = "lixo"
LABELS = (FISH, TRASH)

K = 3
FEATURE_WEIGHTS = np.array([1.2, 1.0, 0.9, 0.9, 0.7, 0.9, 0.6, 0.8, 0.4, 0.5])
TRAIN_SIZE = 60
TEST_FISH = 8
TEST_TRASH = 8

_PALETTES = (
    ("#3b82f6", "#dbeafe", 0.10),
    ("#0ea5e9", "#e0f2fe", 0.14),
    ("#14b8a6", "#ccfbf1", 0.20),
    ("#22c55e", "#dcfce7", 0.26),
    ("#a855f7", "#f3e8ff", 0.46),
    ("#8b5cf6", "#ede9fe", 0.50),
    ("#f97316", "#ffedd5", 0.86),
    ("#ef4444", "#fee2e2", 0.96),
    ("#eab308", "#fef9c3", 0.76),
    ("#ec4899", "#fce7f3", 0.82),
)

_FISH_SHAPES = {
    "fish_round": {"oval": 0.96, "elong": 0.24, "soft": 0.97, "gloss": 0.55},
    "fish_normal": {"oval": 0.86, "elong": 0.50, "soft": 0.92, "gloss": 0.48},
    "fish_long": {"oval": 0.72, "elong": 0.86, "soft": 0.88, "gloss": 0.42},
}

_TRASH_SHAPES = {
    "bottle": {
        "oval": 0.50,
        "elong": 0.86,
        "soft": 0.55,
        "gloss": 0.88,
        "stripes": 0.10,
        "fin": 0.05,
        "tail": 0.05,
        "eye": 0.10,
    },
    "can": {
        "oval": 0.34,
        "elong": 0.56,
        "soft": 0.40,
        "gloss": 0.82,
        "stripes": 0.70,
        "fin": 0.05,
        "tail": 0.05,
        "eye": 0.20,
    },
    "bag": {
        "oval": 0.56,
        "elong": 0.34,
        "soft": 0.72,
        "gloss": 0.30,
        "stripes": 0.10,
        "fin": 0.35,
        "tail": 0.28,
        "eye": 0.05,
    },
    "chinelo": {
        "oval": 0.76,
        "elong": 0.44,
        "soft": 0.80,
        "gloss": 0.35,
        "stripes": 0.18,
        "fin": 0.05,
        "tail": 0.05,
        "eye": 0.04,
    },
    "box": {
        "oval": 0.08,
        "elong": 0.50,
        "soft": 0.12,
        "gloss": 0.28,
        "stripes": 0.08,
        "fin": 0.0,
        "tail": 0.0,
        "eye": 0.0,
    },
    "straw": {
        "oval": 0.20,
        "elong": 0.95,
        "soft": 0.62,
        "gloss": 0.50,
        "stripes": 0.48,
        "fin": 0.0,
        "tail": 0.0,
        "eye": 0.0,
    },
    "tire": {
        "oval": 0.95,
        "elong": 0.06,
        "soft": 0.90,
        "gloss": 0.15,
        "stripes": 0.0,
        "fin": 0.0,
        "tail": 0.0,
        "eye": 0.0,
    },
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
    fin: bool
    tail: bool
    eye: bool
    stripes: bool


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


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _make_item(
    item_id: int,
    kind: str,
    label: str,
    rng: random.Random,
    palette_index: int,
    stripes: bool,
) -> OceanItem:
    color, accent, warm = _PALETTES[palette_index % len(_PALETTES)]
    scale = rng.uniform(0.85, 1.15)
    if label == FISH:
        shape = _FISH_SHAPES[kind]
        fin = rng.random() < 0.9
        tail = True
        eye = True
        oval = shape["oval"]
        elongated = shape["elong"]
        soft = shape["soft"]
        gloss = shape["gloss"]
    else:
        shape = _TRASH_SHAPES[kind]
        fin = rng.random() < shape["fin"]
        tail = rng.random() < shape["tail"]
        eye = rng.random() < shape["eye"]
        stripes = rng.random() < shape["stripes"]
        oval = shape["oval"]
        elongated = shape["elong"]
        soft = shape["soft"]
        gloss = shape["gloss"]
    features = [
        _clamp(oval + rng.uniform(-0.03, 0.03)),
        _clamp(float(fin) + rng.uniform(-0.02, 0.02)),
        _clamp(float(tail) + rng.uniform(-0.02, 0.02)),
        _clamp(float(eye) + rng.uniform(-0.02, 0.02)),
        _clamp(warm + rng.uniform(-0.03, 0.03)),
        _clamp(elongated + rng.uniform(-0.03, 0.03)),
        _clamp(float(stripes) + rng.uniform(-0.02, 0.02)),
        _clamp(soft + rng.uniform(-0.03, 0.03)),
        scale,
        _clamp(gloss + rng.uniform(-0.03, 0.03)),
    ]
    return OceanItem(item_id, kind, label, color, accent, scale, features, fin, tail, eye, stripes)


def build_datasets(seed: int = 42) -> tuple[list[OceanItem], list[OceanItem]]:
    """Banco de treino (60 figuras) e de teste (16 figuras) sem itens repetidos."""
    rng = random.Random(seed)
    fish_kinds = tuple(_FISH_SHAPES)
    trash_kinds = tuple(_TRASH_SHAPES)
    train: list[OceanItem] = []
    for index in range(TRAIN_SIZE):
        number = index // 2
        if index % 2 == 0:
            kind = fish_kinds[number % len(fish_kinds)]
            palette = (number * 3 + 1) % len(_PALETTES)
            stripes = number % 3 != 2
            train.append(_make_item(index + 1, kind, FISH, rng, palette, stripes))
        else:
            kind = trash_kinds[number % len(trash_kinds)]
            palette = (number * 3 + 2) % len(_PALETTES)
            train.append(_make_item(index + 1, kind, TRASH, rng, palette, False))
    test: list[OceanItem] = []
    for index in range(TEST_FISH):
        kind = fish_kinds[(index + 1) % len(fish_kinds)]
        palette = (index * 3 + 5) % len(_PALETTES)
        test.append(_make_item(1001 + index, kind, FISH, rng, palette, index % 2 == 0))
    for index in range(TEST_TRASH):
        kind = trash_kinds[(index + 2) % len(trash_kinds)]
        palette = (index * 3 + 8) % len(_PALETTES)
        test.append(_make_item(2001 + index, kind, TRASH, rng, palette, False))
    rng.shuffle(test)
    return train, test


def _insight(accuracy: float, labeled: int, inverted: bool) -> str:
    if inverted:
        return (
            "Você ensinou ao contrário! A IA aprendeu exatamente o que você "
            "rotulou e errou com certeza."
        )
    if labeled < 6:
        return "Com poucos exemplos a IA ainda fica em dúvida. Tente classificar mais figuras!"
    if accuracy >= 0.8:
        return "Com bons exemplos variados, a IA aprendeu o padrão!"
    if accuracy >= 0.65:
        return "A IA já acerta bastante, mas ainda confunde alguns objetos. Rotule mais figuras variadas!"
    return "A IA ainda confunde muita coisa. Adicione mais exemplos variados e treine de novo."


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


def _small_data_uncertainty(labeled: int) -> float:
    return min(0.45, max(0.05, 0.55 - 0.04 * labeled))


def _flip_threshold(item: OceanItem, seed: int) -> float:
    return random.Random(item.item_id * 7919 + seed).random()


class FishTrashSession:
    """Rótulos do aluno e a avaliação do classificador sobre o conjunto de teste."""

    def __init__(self, seed: int = 42):
        self._seed = seed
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

    def upcoming_items(self, count: int = 4) -> list[OceanItem]:
        start = self._cursor + 1
        return self._train[start : start + max(0, count)]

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
        if self.fish_count < 2 or self.trash_count < 2:
            return True, "Poucos exemplos: a IA vai errar bastante. O ideal é pelo menos 2 de cada."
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
        uncertainty = _small_data_uncertainty(len(examples))
        predictions = []
        for item in self._test:
            predicted, confidence = _predict(item, matrix, labels, mean, std, k)
            if _flip_threshold(item, self._seed) < uncertainty:
                predicted = TRASH if predicted == FISH else FISH
            confidence *= 1.0 - 0.5 * uncertainty
            predictions.append(
                TestPrediction(item, predicted, confidence, predicted == item.true_label)
            )
        correct = sum(prediction.correct for prediction in predictions)
        accuracy = correct / len(predictions)
        mean_confidence = sum(prediction.confidence for prediction in predictions) / len(
            predictions
        )
        inverted = len(examples) >= 8 and accuracy <= 0.25 and mean_confidence >= 0.5
        return EvaluationReport(
            accuracy=accuracy,
            correct_count=correct,
            total_count=len(predictions),
            predictions=predictions,
            insight=_insight(accuracy, len(examples), inverted),
            inverted_labels=inverted,
        )

    def reset(self) -> None:
        self._labels.clear()
        self._cursor = 0
