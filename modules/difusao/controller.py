"""
Estado e ações da tela "Como funciona a Difusão" (Page.qml só lê e chama isto).

Os quadros de cada cena são JPEGs em memória (ui.images); a animação só troca
de quadro, então nada é recalculado na CPU do Raspberry Pi durante o play.
"""

from __future__ import annotations

import hashlib
import itertools
from collections.abc import Callable, Coroutine

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from api.llm_client import LLMError
from modules.difusao.logic import (
    PRESETS,
    TOTAL_STEPS,
    build_denoising_frames,
    decode_image_bytes,
    render_preset_image,
    step_description,
)
from stt.dictation import VoiceDictation
from ui import images

STEP_INTERVAL_MS = 350
_MAX_PROMPT = 200
_entries = itertools.count(1)


class DiffusionController(QObject):
    changed = Signal()
    promptChanged = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        services,
        llm,
        spawn: Callable[[Coroutine], None],
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._llm = llm
        self._spawn = spawn
        self._closed = False
        self._busy = False
        self._status = ""
        self._error = False
        self._prefix = ""
        self._urls: list[str] = []
        self._image = ""
        self._prompt = ""
        self._prompt_text = ""
        self._step = 0
        self._recording = False
        self._transcribing = False
        self._timer = QTimer(self)
        self._timer.setInterval(STEP_INTERVAL_MS)
        self._timer.timeout.connect(self._tick)
        self._dictation = VoiceDictation(
            services, spawn, self._on_dictated, self._on_dictation_state
        )
        self.selectPreset(PRESETS[0]["id"])
        if self.canGenerateCustom:
            self._dictation.open()

    def _get_title(self) -> str:
        return self._title

    def _get_image(self) -> str:
        return self._image

    def _get_step(self) -> int:
        return self._step

    def _get_total_steps(self) -> int:
        return TOTAL_STEPS

    def _get_noise_pct(self) -> int:
        return step_description(self._step)[0]

    def _get_step_hint(self) -> str:
        return step_description(self._step)[1]

    def _get_playing(self) -> bool:
        return self._timer.isActive()

    def _get_busy(self) -> bool:
        return self._busy

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_prompt(self) -> str:
        return self._prompt

    def _get_presets(self) -> list[dict[str, str]]:
        return PRESETS

    def _get_can_generate(self) -> bool:
        return self._llm is not None

    def _get_prompt_text(self) -> str:
        return self._prompt_text

    def _get_mic_label(self) -> str:
        if self._recording:
            return "⏹ Parar"
        if self._transcribing:
            return "Transcrevendo…"
        return "🎤 Falar"

    def _get_mic_kind(self) -> str:
        return "danger" if self._recording else "secondary"

    def _get_mic_enabled(self) -> bool:
        return (
            self.canGenerateCustom
            and self._dictation.available
            and not self._busy
            and not self._transcribing
        )

    def _get_recording(self) -> bool:
        return self._recording

    title = Property(str, _get_title, constant=True)
    currentImage = Property(str, _get_image, notify=changed)
    step = Property(int, _get_step, notify=changed)
    totalSteps = Property(int, _get_total_steps, constant=True)
    noisePct = Property(int, _get_noise_pct, notify=changed)
    stepHint = Property(str, _get_step_hint, notify=changed)
    playing = Property(bool, _get_playing, notify=changed)
    busy = Property(bool, _get_busy, notify=changed)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    activePrompt = Property(str, _get_prompt, notify=changed)
    presets = Property("QVariantList", _get_presets, constant=True)
    canGenerateCustom = Property(bool, _get_can_generate, constant=True)
    promptText = Property(str, _get_prompt_text, notify=promptChanged)
    micLabel = Property(str, _get_mic_label, notify=changed)
    micKind = Property(str, _get_mic_kind, notify=changed)
    micEnabled = Property(bool, _get_mic_enabled, notify=changed)
    recording = Property(bool, _get_recording, notify=changed)

    @Slot(str)
    def selectPreset(self, preset_id: str) -> None:
        if self._closed or self._busy:
            return
        preset = next((item for item in PRESETS if item["id"] == preset_id), None)
        if preset is None:
            return
        self._timer.stop()
        image = render_preset_image(preset_id)
        self._load(
            build_denoising_frames(image, seed=_scene_seed(preset["prompt"])),
            preset["prompt"],
        )
        self._status = ""
        self._error = False
        self._show_step()

    @Slot(int)
    def setStep(self, step: int) -> None:
        if self._closed or self._busy:
            return
        self._timer.stop()
        self._step = max(0, min(TOTAL_STEPS - 1, int(step)))
        self._show_step()

    @Slot()
    def nextStep(self) -> None:
        if self._closed or self._busy:
            return
        self._timer.stop()
        self._step = min(TOTAL_STEPS - 1, self._step + 1)
        self._show_step()

    @Slot()
    def prevStep(self) -> None:
        if self._closed or self._busy:
            return
        self._timer.stop()
        self._step = max(0, self._step - 1)
        self._show_step()

    @Slot()
    def togglePlay(self) -> None:
        if self._closed or self._busy:
            return
        if self._timer.isActive():
            self._timer.stop()
            self.changed.emit()
            return
        if self._step >= TOTAL_STEPS - 1:
            self._step = 0
        self._timer.start()
        self._show_step()

    @Slot(str)
    def setPromptText(self, text: str) -> None:
        text = text[:_MAX_PROMPT]
        if self._closed or text == self._prompt_text:
            return
        self._prompt_text = text
        self.promptChanged.emit()

    @Slot(str)
    def generateCustom(self, prompt: str) -> None:
        if self._closed or self._busy:
            return
        text = prompt.strip()[:_MAX_PROMPT]
        if self._llm is None:
            self._show("Para gerar sua cena, configure a chave da IA.", error=True)
            return
        if not text:
            self._show("Descreva a cena primeiro.", error=True)
            return
        self._timer.stop()
        self._prompt_text = text
        self.promptChanged.emit()
        self._busy = True
        self._show("Gerando sua imagem… isso pode levar alguns segundos.")
        self._spawn(self._generate(text))

    @Slot()
    def toggleMic(self) -> None:
        if self._closed or self._busy or not self.canGenerateCustom:
            return
        self._dictation.toggle()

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

    async def shutdown(self) -> None:
        self.close()
        await self._dictation.close()

    async def _generate(self, prompt: str) -> None:
        try:
            data = await self._llm.generate_image(prompt)
            frames = build_denoising_frames(decode_image_bytes(data), seed=_scene_seed(prompt))
        except (LLMError, ValueError) as exc:
            if not self._closed:
                self._busy = False
                self._show(f"Deu erro: {exc}", error=True)
            return
        if self._closed:
            return
        self._busy = False
        self._load(frames, prompt)
        self._show("Pronto! Veja a imagem nascer do ruído.")

    def _tick(self) -> None:
        if self._closed:
            self._timer.stop()
            return
        if self._step >= TOTAL_STEPS - 1:
            self._timer.stop()
            self.changed.emit()
            return
        self._step += 1
        self._show_step()

    def _load(self, frames: list[bytes], prompt: str) -> None:
        old_prefix, self._prefix = self._prefix, f"difusao{next(_entries)}-"
        if old_prefix:
            images.drop(old_prefix)
        self._urls = [
            images.put(f"{self._prefix}{index}", data) for index, data in enumerate(frames)
        ]
        self._prompt = prompt
        self._step = 0

    def _show_step(self) -> None:
        self._image = self._urls[self._step] if self._urls else ""
        self.changed.emit()

    def _show(self, status: str, *, error: bool = False) -> None:
        self._status, self._error = status, error
        self.changed.emit()

    def _on_dictated(self, text: str) -> None:
        if self._closed:
            return
        self._prompt_text = text.strip()[:_MAX_PROMPT]
        self.promptChanged.emit()

    def _on_dictation_state(self, recording: bool, transcribing: bool, label: str) -> None:
        if self._closed:
            return
        self._recording = recording
        self._transcribing = transcribing
        if label and not recording and not transcribing:
            self._status = label
            self._error = "Não " in label or "indisponível" in label.lower()
        self.changed.emit()


def _scene_seed(text: str) -> int:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")
