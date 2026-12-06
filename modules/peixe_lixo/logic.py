"""
Regra do "Peixe ou Lixo": gera um banco grande de figuras oceânicas
determinísticas, separa treino e teste e treina uma regressão logística de
verdade apenas com os rótulos do aluno.

Sem Qt: a atividade inteira é testada em tests/test_peixe_lixo_logic.py. Cada
figura vira um vetor de dez características que a criança enxerga (forma,
nadadeira, cauda, olho, cor, proporção, listras, contorno, tamanho e brilho).
Peixes e lixos compartilham cores, formatos e detalhes com ruído, então poucos
exemplos ainda confundem o modelo. O treino usa SGD com mini-lotes pequenos e
poucas épocas: o número de passos de gradiente cresce com o dataset, e a
acurácia só sobe quando o aluno rotula muitas figuras variadas.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

FISH = "peixe"
TRASH = "lixo"
LABELS = (FISH, TRASH)

BATCH_SIZE = 2
LEARNING_RATE = 0.03
EPOCHS = 3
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
    "fish_round": (0.92, 0.24),
    "fish_normal": (0.84, 0.52),
    "fish_long": (0.70, 0.88),
}

_TRASH_SHAPES = {
    "bottle": {
        "oval": 0.46,
        "elong": 0.86,
        "fin": 0.10,
        "tail": 0.08,
        "eye": 0.14,
        "stripes": 0.12,
    },
    "can": {"oval": 0.34, "elong": 0.60, "fin": 0.08, "tail": 0.06, "eye": 0.22, "stripes": 0.55},
    "bag": {"oval": 0.58, "elong": 0.36, "fin": 0.42, "tail": 0.34, "eye": 0.06, "stripes": 0.14},
    "chinelo": {
        "oval": 0.74,
        "elong": 0.42,
        "fin": 0.12,
        "tail": 0.10,
        "eye": 0.06,
        "stripes": 0.20,
    },
    "box": {"oval": 0.20, "elong": 0.50, "fin": 0.04, "tail": 0.02, "eye": 0.02, "stripes": 0.10},
    "straw": {"oval": 0.26, "elong": 0.92, "fin": 0.02, "tail": 0.02, "eye": 0.02, "stripes": 0.44},
    "tire": {"oval": 0.92, "elong": 0.10, "fin": 0.02, "tail": 0.02, "eye": 0.02, "stripes": 0.04},
}

_NOISE = 0.14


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


def _burst_labels(rng: random.Random, total: int) -> list[str]:
    labels: list[str] = []
    remaining = {FISH: total // 2, TRASH: total - total // 2}
    while len(labels) < total:
        if remaining[FISH] == remaining[TRASH]:
            kind = rng.choice([FISH, TRASH])
        else:
            kind = FISH if remaining[FISH] > remaining[TRASH] else TRASH
        size = min(rng.randint(1, 4), remaining[kind])
        labels.extend([kind] * size)
        remaining[kind] -= size
    return labels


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
        oval, elongated = _FISH_SHAPES[kind]
        fin = rng.random() < 0.74
        tail = rng.random() < 0.82
        eye = rng.random() < 0.76
        stripes = rng.random() < 0.50
        soft = 0.84 + 0.12 * rng.gauss(0, 1)
        gloss = 0.70 + 0.14 * rng.gauss(0, 1)
    else:
        shape = _TRASH_SHAPES[kind]
        fin = rng.random() < shape["fin"]
        tail = rng.random() < shape["tail"]
        eye = rng.random() < shape["eye"]
        stripes = rng.random() < shape["stripes"]
        oval = shape["oval"]
        elongated = shape["elong"]
        soft = 0.56 + 0.12 * rng.gauss(0, 1)
        gloss = 0.42 + 0.14 * rng.gauss(0, 1)
    features = [
        _clamp(oval + _NOISE * rng.gauss(0, 1)),
        _clamp(float(fin) + _NOISE * rng.gauss(0, 1)),
        _clamp(float(tail) + _NOISE * rng.gauss(0, 1)),
        _clamp(float(eye) + _NOISE * rng.gauss(0, 1)),
        _clamp(warm + _NOISE * rng.gauss(0, 1)),
        _clamp(elongated + _NOISE * rng.gauss(0, 1)),
        _clamp(float(stripes) + _NOISE * rng.gauss(0, 1)),
        _clamp(soft + _NOISE * rng.gauss(0, 1)),
        _clamp(scale + _NOISE * rng.gauss(0, 1)),
        _clamp(gloss + _NOISE * rng.gauss(0, 1)),
    ]
    return OceanItem(item_id, kind, label, color, accent, scale, features, fin, tail, eye, stripes)


def build_datasets(seed: int = 42) -> tuple[list[OceanItem], list[OceanItem]]:
    """Banco de treino (60 figuras em rajadas) e de teste (16 figuras) separados."""
    rng = random.Random(seed)
    fish_kinds = tuple(_FISH_SHAPES)
    trash_kinds = tuple(_TRASH_SHAPES)
    train: list[OceanItem] = []
    fish_index = 0
    trash_index = 0
    for index, label in enumerate(_burst_labels(rng, TRAIN_SIZE)):
        if label == FISH:
            kind = fish_kinds[fish_index % len(fish_kinds)]
            palette = (fish_index * 3 + 1) % len(_PALETTES)
            fish_index += 1
        else:
            kind = trash_kinds[trash_index % len(trash_kinds)]
            palette = (trash_index * 3 + 2) % len(_PALETTES)
            trash_index += 1
        train.append(_make_item(index + 1, kind, label, rng, palette, False))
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
    if accuracy >= 0.85:
        return "Com bons exemplos variados, a IA aprendeu o padrão!"
    if accuracy >= 0.72:
        return "A IA já acerta bastante, mas ainda confunde alguns objetos. Rotule mais figuras variadas!"
    return "A IA ainda confunde muita coisa. Adicione mais exemplos variados e treine de novo."


def _standardize(features: list[list[float]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    matrix = np.array(features, dtype=float)
    mean = matrix.mean(axis=0)
    std = matrix.std(axis=0)
    std[std < 1e-9] = 1.0
    return (matrix - mean) / std, mean, std


class _LogisticModel:
    def __init__(self, seed: int):
        self._rng = np.random.default_rng(seed)
        self.weights = self._rng.normal(0, 1.0 / np.sqrt(10), 10)
        self.bias = 0.0

    def predict_proba(self, matrix: np.ndarray) -> np.ndarray:
        scores = matrix @ self.weights + self.bias
        return 1.0 / (1.0 + np.exp(-scores))

    def fit(self, matrix: np.ndarray, labels: np.ndarray, seed: int) -> None:
        rng = np.random.default_rng(seed)
        for _ in range(EPOCHS):
            order = rng.permutation(len(matrix))
            for start in range(0, len(matrix), BATCH_SIZE):
                batch = order[start : start + BATCH_SIZE]
                error = (self.predict_proba(matrix[batch]) - labels[batch]) / len(batch)
                self.weights -= LEARNING_RATE * (matrix[batch].T @ error)
                self.bias -= LEARNING_RATE * error.sum()


def _confidence(probability: float, labeled: int) -> float:
    margin = abs(2.0 * probability - 1.0)
    trust = min(1.0, labeled / 20.0)
    return 0.5 + 0.48 * margin * trust


class FishTrashSession:
    """Rótulos do aluno e a avaliação do modelo sobre o conjunto de teste."""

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
        targets = np.array(
            [1.0 if self._labels[item.item_id] == FISH else 0.0 for item in examples]
        )
        model = _LogisticModel(self._seed)
        model.fit(matrix, targets, self._seed)
        predictions = []
        for item in self._test:
            vector = (np.array(item.features) - mean) / std
            probability = float(model.predict_proba(vector.reshape(1, -1))[0])
            predicted = FISH if probability >= 0.5 else TRASH
            predictions.append(
                TestPrediction(
                    item,
                    predicted,
                    _confidence(probability, len(examples)),
                    predicted == item.true_label,
                )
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
