"""
Estado e ações da tela "Como funciona a Difusão" (Page.qml só lê e chama isto).

Os quadros de cada trajetória ficam em JPEG na memória (ui.images); a animação
apenas troca de quadro, sem recalcular nada na CPU do Raspberry Pi.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from modules.difusao.logic import (
    TrajectoryPreset,
    discover_presets,
    load_trajectory_frames,
    step_description,
)
from ui import images

STEP_INTERVAL_MS = 350
_entries = itertools.count(1)


class DiffusionController(QObject):
    changed = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        presets: list[TrajectoryPreset] | None = None,
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._closed = False
        self._presets = list(presets) if presets is not None else discover_presets()
        self._preset = self._presets[0] if self._presets else None
        self._status = ""
        self._error = False
        self._prefix = ""
        self._urls: list[str] = []
        self._image = ""
        self._prompt = ""
        self._step = 0
        self._total = 0
        self._timer = QTimer(self)
        self._timer.setInterval(STEP_INTERVAL_MS)
        self._timer.timeout.connect(self._tick)
        if self._preset is not None:
            self.selectPreset(self._preset.id)

    def _get_title(self) -> str:
        return self._title

    def _get_image(self) -> str:
        return self._image

    def _get_step(self) -> int:
        return self._step

    def _get_total_steps(self) -> int:
        return self._total

    def _get_noise_pct(self) -> int:
        return step_description(self._step, self._total)[0]

    def _get_step_hint(self) -> str:
        return step_description(self._step, self._total)[1]

    def _get_playing(self) -> bool:
        return self._timer.isActive()

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_prompt(self) -> str:
        return self._prompt

    def _get_presets(self) -> list[dict[str, str]]:
        return [
            {"id": preset.id, "title": preset.title, "prompt": preset.prompt}
            for preset in self._presets
        ]

    def _get_source_badge(self) -> str:
        if self._preset is not None and self._preset.source == "precomputed":
            return "Trajetória real (offline)"
        return "Exemplo local (offline)"

    title = Property(str, _get_title, constant=True)
    currentImage = Property(str, _get_image, notify=changed)
    step = Property(int, _get_step, notify=changed)
    totalSteps = Property(int, _get_total_steps, notify=changed)
    noisePct = Property(int, _get_noise_pct, notify=changed)
    stepHint = Property(str, _get_step_hint, notify=changed)
    playing = Property(bool, _get_playing, notify=changed)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    activePrompt = Property(str, _get_prompt, notify=changed)
    presets = Property("QVariantList", _get_presets, constant=True)
    sourceBadge = Property(str, _get_source_badge, notify=changed)

    @Slot(str)
    def selectPreset(self, preset_id: str) -> None:
        if self._closed:
            return
        preset = next((item for item in self._presets if item.id == preset_id), None)
        if preset is None:
            return
        try:
            frames = load_trajectory_frames(preset)
        except (OSError, ValueError) as exc:
            self._show(f"Não consegui abrir a trajetória: {exc}", error=True)
            return
        self._timer.stop()
        self._load(frames, preset)
        self._status = ""
        self._error = False
        self._show_step()

    @Slot(int)
    def setStep(self, step: int) -> None:
        if self._closed or self._total == 0:
            return
        self._timer.stop()
        self._step = max(0, min(self._total - 1, int(step)))
        self._show_step()

    @Slot()
    def nextStep(self) -> None:
        if self._closed or self._total == 0:
            return
        self._timer.stop()
        self._step = min(self._total - 1, self._step + 1)
        self._show_step()

    @Slot()
    def prevStep(self) -> None:
        if self._closed or self._total == 0:
            return
        self._timer.stop()
        self._step = max(0, self._step - 1)
        self._show_step()

    @Slot()
    def togglePlay(self) -> None:
        if self._closed or self._total == 0:
            return
        if self._timer.isActive():
            self._timer.stop()
            self.changed.emit()
            return
        if self._step >= self._total - 1:
            self._step = 0
        self._timer.start()
        self._show_step()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._timer.stop()
        if self._prefix:
            images.drop(self._prefix)
        self._prefix = ""
        self._urls = []
        self._image = ""

    def _tick(self) -> None:
        if self._closed:
            self._timer.stop()
            return
        if self._step >= self._total - 1:
            self._timer.stop()
            self.changed.emit()
            return
        self._step += 1
        self._show_step()

    def _load(self, frames: list[bytes], preset: TrajectoryPreset) -> None:
        old_prefix, self._prefix = self._prefix, f"difusao{next(_entries)}-"
        if old_prefix:
            images.drop(old_prefix)
        self._urls = [
            images.put(f"{self._prefix}{index}", data) for index, data in enumerate(frames)
        ]
        self._preset = preset
        self._prompt = preset.prompt
        self._total = len(frames)
        self._step = 0

    def _show_step(self) -> None:
        self._image = self._urls[self._step] if self._urls else ""
        self.changed.emit()

    def _show(self, status: str, *, error: bool = False) -> None:
        self._status, self._error = status, error
        self.changed.emit()
