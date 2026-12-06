"""
Estado e ações da tela "Ler escrita manual" (Page.qml só lê e chama isto).

O quadro tem CANVAS_SIZE×CANVAS_SIZE pixels, onde o controller pinta os traços;
a cada previsão ele reduz para 28×28 (a entrada da rede) e roda o modelo em
segundo plano. `pixels` é o quadro grande e `gridPixels` a versão 28×28.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Coroutine

import numpy as np
from PySide6.QtCore import Property, QObject, Signal, Slot

from modules.escrita_manual.classifier import DigitModelError
from modules.escrita_manual.logic import (
    CANVAS_SIZE,
    downsample,
    format_predictions,
    paint_stroke,
)
from ui.models import ListModel

logger = logging.getLogger(__name__)


class HandwritingController(QObject):
    changed = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        get_classifier: Callable[[], Awaitable],
        spawn: Callable[[Coroutine], None],
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._get_classifier = get_classifier
        self._spawn = spawn
        self._grid = np.zeros((CANVAS_SIZE, CANVAS_SIZE), dtype=np.float32)
        self._probabilities = ListModel(["digit", "confidence", "winner"], self)
        self._predicted_digit = ""
        self._predicted_confidence = 0.0
        self._has_ink = False
        self._show_grid = False
        self._status = ""
        self._error = False
        self._generation = 0
        self._closed = False
        self._reset_probabilities()

    def _get_title(self) -> str:
        return self._title

    def _get_predicted_digit(self) -> str:
        return self._predicted_digit

    def _get_predicted_confidence(self) -> float:
        return self._predicted_confidence

    def _get_has_ink(self) -> bool:
        return self._has_ink

    def _get_show_grid(self) -> bool:
        return self._show_grid

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_probabilities(self) -> ListModel:
        return self._probabilities

    def _get_pixels(self) -> list[float]:
        return self._grid.reshape(-1).tolist()

    def _get_grid_pixels(self) -> list[float]:
        return downsample(self._grid).reshape(-1).tolist()

    title = Property(str, _get_title, constant=True)
    predictedDigit = Property(str, _get_predicted_digit, notify=changed)
    predictedConfidence = Property(float, _get_predicted_confidence, notify=changed)
    hasInk = Property(bool, _get_has_ink, notify=changed)
    showGrid = Property(bool, _get_show_grid, notify=changed)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    probabilities = Property(QObject, _get_probabilities, constant=True)
    pixels = Property("QVariantList", _get_pixels, notify=changed)
    gridPixels = Property("QVariantList", _get_grid_pixels, notify=changed)

    @Slot(float, float, float, float)
    def drawStroke(self, x0: float, y0: float, x1: float, y1: float) -> None:
        if self._closed:
            return
        if self._predicted_digit or self._status or self._error:
            self._predicted_digit = ""
            self._predicted_confidence = 0.0
            self._status = ""
            self._error = False
            self._reset_probabilities()
        self._generation += 1
        paint_stroke(self._grid, x0, y0, x1, y1)
        self._has_ink = True
        self.changed.emit()

    @Slot()
    def finishStroke(self) -> None:
        if self._closed or not self._has_ink:
            return
        self._status = "Olhando o desenho…"
        self._error = False
        self.changed.emit()
        self._spawn(self._predict(self._generation, self._grid.copy()))

    @Slot()
    def clear(self) -> None:
        if self._closed:
            return
        self._grid.fill(0.0)
        self._predicted_digit = ""
        self._predicted_confidence = 0.0
        self._has_ink = False
        self._status = ""
        self._error = False
        self._generation += 1
        self._reset_probabilities()
        self.changed.emit()

    @Slot()
    def toggleGrid(self) -> None:
        if self._closed:
            return
        self._show_grid = not self._show_grid
        self.changed.emit()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        self._closed = True

    async def _predict(self, generation: int, grid: np.ndarray) -> None:
        try:
            classifier = await self._get_classifier()
            probs = await asyncio.to_thread(classifier.predict, grid)
        except DigitModelError as exc:
            self._fail(generation, str(exc))
            return
        except Exception as exc:
            logger.warning(
                "Falha inesperada na previsão de escrita manual (%s).", type(exc).__name__
            )
            self._fail(generation, "Não consegui reconhecer o desenho. Limpe e tente de novo.")
            return
        if self._closed or generation != self._generation:
            return
        self._apply(probs)

    def _fail(self, generation: int, message: str) -> None:
        if self._closed or generation != self._generation:
            return
        self._status = message
        self._error = True
        self.changed.emit()

    def _apply(self, probs: np.ndarray) -> None:
        predictions = format_predictions(probs)
        winner = next((item for item in predictions if item["winner"]), predictions[0])
        for row, item in enumerate(predictions):
            self._probabilities.update(row, **item)
        self._predicted_digit = str(winner["digit"])
        self._predicted_confidence = float(winner["confidence"])
        self._status = f"Parece ser {self._predicted_digit}. Desenhe outro para testar."
        self._error = False
        self.changed.emit()

    def _reset_probabilities(self) -> None:
        if self._probabilities.rowCount() == 0:
            for digit in range(10):
                self._probabilities.append(
                    {"digit": str(digit), "confidence": 0.0, "winner": False}
                )
            return
        for row in range(10):
            self._probabilities.update(row, confidence=0.0, winner=False)
