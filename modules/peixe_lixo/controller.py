"""
Estado e ações da tela "Peixe ou Lixo" (Page.qml só lê e chama isto).

O aluno rotula figuras; train() treina o KNN de logic.py com esses rótulos e
mostra a avaliação no conjunto de teste separado. classifyMore() mantém os
rótulos para a acurácia subir com mais exemplos; reset() recomeça do zero.
"""

from __future__ import annotations

import time
from collections.abc import Callable

from PySide6.QtCore import Property, QObject, Signal, Slot

from modules.peixe_lixo.logic import FISH, TRASH, FishTrashSession, OceanItem
from ui.models import ListModel

_PREDICTED_NAMES = {FISH: "Peixe", TRASH: "Lixo"}
_QUEUE_SIZE = 4


def _item_payload(item: OceanItem) -> dict:
    return {
        "kind": item.kind,
        "color": item.color,
        "accent": item.accent,
        "scale": item.scale,
        "fin": item.fin,
        "tail": item.tail,
        "eye": item.eye,
        "stripes": item.stripes,
    }


class FishTrashController(QObject):
    changed = Signal()

    def __init__(self, title: str, go_back: Callable[[], None], min_interval_s: float = 0.25):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._min_interval_s = min_interval_s
        self._last_label_time = 0.0
        self._session = FishTrashSession()
        self._phase = "label"
        self._results = ListModel(
            [
                "kind",
                "bodyColor",
                "accentColor",
                "itemScale",
                "fin",
                "tail",
                "eye",
                "stripes",
                "predicted",
                "confidenceText",
                "correct",
                "badge",
            ],
            self,
        )
        self._accuracy_text = ""
        self._insight_text = ""
        self._status = ""
        self._error = False
        self._correct_count = 0
        self._wrong_count = 0
        self._total_count = 0
        self._closed = False

    def _get_title(self) -> str:
        return self._title

    def _get_phase(self) -> str:
        return self._phase

    def _get_labeled_count(self) -> int:
        return self._session.labeled_count

    def _get_fish_count(self) -> int:
        return self._session.fish_count

    def _get_trash_count(self) -> int:
        return self._session.trash_count

    def _get_counter_text(self) -> str:
        fish = self._session.fish_count
        trash = self._session.trash_count
        return (
            f"Rotulados: {self._session.labeled_count} "
            f"({fish} {'peixe' if fish == 1 else 'peixes'} · "
            f"{trash} {'lixo' if trash == 1 else 'lixos'})"
        )

    def _get_has_item(self) -> bool:
        return self._session.has_item

    def _get_can_train(self) -> bool:
        return self._session.can_train()[0]

    def _get_train_hint(self) -> str:
        return self._session.can_train()[1]

    def _get_current_item(self) -> dict:
        item = self._session.current_item()
        return _item_payload(item) if item is not None else {}

    def _get_queue(self) -> list[dict]:
        return [_item_payload(item) for item in self._session.upcoming_items(_QUEUE_SIZE)]

    def _get_results(self) -> ListModel:
        return self._results

    def _get_accuracy_text(self) -> str:
        return self._accuracy_text

    def _get_insight_text(self) -> str:
        return self._insight_text

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_correct_count(self) -> int:
        return self._correct_count

    def _get_wrong_count(self) -> int:
        return self._wrong_count

    def _get_total_count(self) -> int:
        return self._total_count

    title = Property(str, _get_title, constant=True)
    phase = Property(str, _get_phase, notify=changed)
    labeledCount = Property(int, _get_labeled_count, notify=changed)
    fishCount = Property(int, _get_fish_count, notify=changed)
    trashCount = Property(int, _get_trash_count, notify=changed)
    counterText = Property(str, _get_counter_text, notify=changed)
    hasItem = Property(bool, _get_has_item, notify=changed)
    canTrain = Property(bool, _get_can_train, notify=changed)
    trainHint = Property(str, _get_train_hint, notify=changed)
    currentItem = Property("QVariantMap", _get_current_item, notify=changed)
    queue = Property("QVariantList", _get_queue, notify=changed)
    results = Property(QObject, _get_results, constant=True)
    accuracyText = Property(str, _get_accuracy_text, notify=changed)
    insightText = Property(str, _get_insight_text, notify=changed)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    correctCount = Property(int, _get_correct_count, notify=changed)
    wrongCount = Property(int, _get_wrong_count, notify=changed)
    totalCount = Property(int, _get_total_count, notify=changed)

    @Slot()
    def labelFish(self) -> None:
        self._label(FISH)

    @Slot()
    def labelTrash(self) -> None:
        self._label(TRASH)

    @Slot()
    def train(self) -> None:
        if self._closed or self._phase != "label":
            return
        ready, hint = self._session.can_train()
        if not ready:
            self._status, self._error = hint, True
            self.changed.emit()
            return
        report = self._session.train_and_evaluate()
        self._phase = "results"
        self._results.clear()
        for prediction in report.predictions:
            item = prediction.item
            self._results.append(
                {
                    "kind": item.kind,
                    "bodyColor": item.color,
                    "accentColor": item.accent,
                    "itemScale": item.scale,
                    "fin": item.fin,
                    "tail": item.tail,
                    "eye": item.eye,
                    "stripes": item.stripes,
                    "predicted": _PREDICTED_NAMES[prediction.predicted],
                    "confidenceText": f"{round(prediction.confidence * 100)}%",
                    "correct": prediction.correct,
                    "badge": "✓ Acertou" if prediction.correct else "✕ Errou",
                }
            )
        percent = round(report.accuracy * 100)
        self._accuracy_text = f"Acertou {report.correct_count} de {report.total_count} ({percent}%)"
        self._correct_count = report.correct_count
        self._wrong_count = report.total_count - report.correct_count
        self._total_count = report.total_count
        self._insight_text = report.insight
        self._status, self._error = "", False
        self.changed.emit()

    @Slot()
    def classifyMore(self) -> None:
        if self._closed or self._phase != "results":
            return
        self._phase = "label"
        self._results.clear()
        self._accuracy_text = ""
        self._insight_text = ""
        self._correct_count = 0
        self._wrong_count = 0
        self._total_count = 0
        self._status, self._error = "", False
        self.changed.emit()

    @Slot()
    def reset(self) -> None:
        if self._closed:
            return
        self._session = FishTrashSession()
        self._last_label_time = 0.0
        self._phase = "label"
        self._results.clear()
        self._accuracy_text = ""
        self._insight_text = ""
        self._correct_count = 0
        self._wrong_count = 0
        self._total_count = 0
        self._status, self._error = "", False
        self.changed.emit()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        self._closed = True

    def _label(self, label: str) -> None:
        if self._closed or self._phase != "label" or not self._session.has_item:
            return
        now = time.monotonic()
        if now - self._last_label_time < self._min_interval_s:
            return
        self._session.label_current(label)
        self._last_label_time = now
        self._status, self._error = "", False
        self.changed.emit()
