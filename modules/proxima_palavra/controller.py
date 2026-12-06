"""
Estado e ações da tela "Próxima Palavra" (Page.qml só lê e chama isto).

O LLM é consultado uma vez por rodada; a temperatura é reaplicada localmente
para explicar como ela muda a distribuição sem gastar outra chamada.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine

from PySide6.QtCore import Property, QObject, Signal, Slot

from api.llm_client import LLMError
from modules.proxima_palavra.logic import (
    PRESET_PROMPTS,
    append_word,
    apply_temperature,
    evaluate_guess,
    plain_token,
    shuffle_for_quiz,
)
from stt.dictation import VoiceDictation
from ui.models import ListModel

_ROLES = ["token", "prob", "probText", "isTop", "isChosen"]
_MODES = ("quiz", "explore")
_TEMP_RANGE = (0.1, 2.5)
_GUIDES = {
    "quiz": "Toque na palavra que você acha que a IA vai escolher.",
    "explore": "Toque numa palavra para continuar a frase.",
}


class NextWordController(QObject):
    changed = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        llm,
        services,
        spawn: Callable[[Coroutine], None],
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._llm = llm
        self._spawn = spawn
        self._closed = False
        self._text = ""
        self._mode = "quiz"
        self._temperature = 1.0
        self._busy = False
        self._revealed = False
        self._feedback = ""
        self._feedback_kind = ""
        self._status = ""
        self._error = False
        self._wins = 0
        self._errors = 0
        self._streak = 0
        self._base: list[tuple[str, float]] = []
        self._display: list[tuple[str, float]] = []
        self._chosen = ""
        self._generation = 0
        self._quiz_seed = 0
        self._recording = False
        self._transcribing = False
        self._options = ListModel(_ROLES, self)
        self._dictation = VoiceDictation(services, spawn, self._on_dictated, self._on_voice_state)
        self._dictation.open()

    def _get_title(self) -> str:
        return self._title

    def _get_text(self) -> str:
        return self._text

    def _get_mode(self) -> str:
        return self._mode

    def _get_temperature(self) -> float:
        return self._temperature

    def _get_busy(self) -> bool:
        return self._busy

    def _get_revealed(self) -> bool:
        return self._revealed

    def _get_feedback(self) -> str:
        return self._feedback

    def _get_feedback_kind(self) -> str:
        return self._feedback_kind

    def _get_score_text(self) -> str:
        return f"Acertos: {self._wins} · Erros: {self._errors} · Sequência: {self._streak}"

    def _get_wins(self) -> int:
        return self._wins

    def _get_errors(self) -> int:
        return self._errors

    def _get_streak(self) -> int:
        return self._streak

    def _get_rounds(self) -> int:
        return self._wins + self._errors

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_options(self) -> ListModel:
        return self._options

    def _get_presets(self) -> list[str]:
        return PRESET_PROMPTS

    def _mic(self) -> tuple[str, str, bool]:
        if not self._dictation.available:
            return "Voz indisponível", "secondary", False
        if self._recording:
            return "■ Parar", "danger", True
        if self._transcribing:
            return "Transcrevendo…", "secondary", False
        return "Falar", "success", not self._busy

    def _get_mic_label(self) -> str:
        return self._mic()[0]

    def _get_mic_kind(self) -> str:
        return self._mic()[1]

    def _get_mic_enabled(self) -> bool:
        return self._mic()[2]

    def _get_recording(self) -> bool:
        return self._recording

    title = Property(str, _get_title, constant=True)
    text = Property(str, _get_text, notify=changed)
    mode = Property(str, _get_mode, notify=changed)
    temperature = Property(float, _get_temperature, notify=changed)
    busy = Property(bool, _get_busy, notify=changed)
    revealed = Property(bool, _get_revealed, notify=changed)
    feedback = Property(str, _get_feedback, notify=changed)
    feedbackKind = Property(str, _get_feedback_kind, notify=changed)
    scoreText = Property(str, _get_score_text, notify=changed)
    wins = Property(int, _get_wins, notify=changed)
    errors = Property(int, _get_errors, notify=changed)
    streak = Property(int, _get_streak, notify=changed)
    rounds = Property(int, _get_rounds, notify=changed)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    options = Property(QObject, _get_options, constant=True)
    presets = Property("QVariantList", _get_presets, constant=True)
    micLabel = Property(str, _get_mic_label, notify=changed)
    micKind = Property(str, _get_mic_kind, notify=changed)
    micEnabled = Property(bool, _get_mic_enabled, notify=changed)
    recording = Property(bool, _get_recording, notify=changed)

    @Slot(str)
    def setText(self, text: str) -> None:
        if self._closed or text == self._text:
            return
        self._text = text
        self._invalidate()
        self.changed.emit()

    @Slot(str)
    def pickPreset(self, text: str) -> None:
        if self._closed:
            return
        self.setText(text)
        self._status = "Toque em Prever próxima para começar."
        self.changed.emit()

    @Slot(str)
    def setMode(self, mode: str) -> None:
        if self._closed or mode not in _MODES or mode == self._mode:
            return
        self._mode = mode
        self._revealed = False
        self._chosen = ""
        self._feedback = ""
        self._feedback_kind = ""
        if self._base:
            self._status = _GUIDES[mode]
            self._rebuild()
        self.changed.emit()

    @Slot(float)
    def setTemperature(self, value: float) -> None:
        if self._closed:
            return
        value = max(_TEMP_RANGE[0], min(_TEMP_RANGE[1], value))
        if abs(value - self._temperature) < 1e-6:
            return
        self._temperature = value
        if self._base:
            self._rebuild()
        self.changed.emit()

    @Slot()
    def predict(self) -> None:
        if self._closed or self._busy:
            return
        text = self._text.strip()
        if not text:
            self._status = "Escreva ou fale uma frase para começar."
            self._error = True
            self.changed.emit()
            return
        self._generation += 1
        self._quiz_seed = self._generation
        self._busy = True
        self._error = False
        self._revealed = False
        self._feedback = ""
        self._feedback_kind = ""
        self._chosen = ""
        self._base = []
        self._display = []
        self._options.clear()
        self._status = "Pensando na próxima palavra…"
        self.changed.emit()
        self._spawn(self._predict(self._generation, text))

    @Slot(int)
    def chooseOption(self, index: int) -> None:
        if self._closed or self._busy or not 0 <= index < len(self._display):
            return
        token = self._display[index][0]
        if self._mode == "quiz":
            if self._revealed:
                return
            result = evaluate_guess(self._base, token)
            self._chosen = plain_token(token)
            self._revealed = True
            self._feedback = result["message"]
            if result["correct"]:
                self._wins += 1
                self._streak += 1
                self._feedback_kind = "success"
            else:
                self._errors += 1
                self._streak = 0
                self._feedback_kind = "error"
            self._rebuild()
            self.changed.emit()
            return
        self._text = append_word(self._text, token)
        self._feedback = ""
        self._feedback_kind = ""
        self._chosen = ""
        self.changed.emit()
        self.predict()

    @Slot(int)
    def playWord(self, index: int) -> None:
        self.chooseOption(index)

    @Slot()
    def continueNext(self) -> None:
        if self._closed or self._busy or self._mode != "quiz" or not self._revealed:
            return
        top = self._top_token()
        if not top:
            return
        self._text = append_word(self._text, top)
        self._revealed = False
        self._feedback = ""
        self._feedback_kind = ""
        self._chosen = ""
        self.changed.emit()
        self.predict()

    @Slot()
    def reset(self) -> None:
        if self._closed:
            return
        self._text = ""
        self._wins = 0
        self._errors = 0
        self._streak = 0
        self._invalidate()
        self.changed.emit()

    @Slot()
    def toggleMic(self) -> None:
        if not self._closed:
            self._dictation.toggle()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._busy = False
        self._generation += 1
        await self._dictation.close()

    async def _predict(self, generation: int, text: str) -> None:
        try:
            candidates = await self._llm.next_token_probs(text, temperature=1.0, top_k=5)
        except LLMError as exc:
            if self._closed or generation != self._generation:
                return
            self._busy = False
            self._status = str(exc)
            self._error = True
            self.changed.emit()
            return
        if self._closed or generation != self._generation:
            return
        self._busy = False
        if not candidates:
            self._status = "A IA não devolveu palavras. Tente outra frase."
            self._error = True
            self.changed.emit()
            return
        self._base = list(candidates)
        self._error = False
        self._status = _GUIDES[self._mode]
        self._rebuild()
        self.changed.emit()

    def _invalidate(self) -> None:
        self._generation += 1
        self._busy = False
        self._base = []
        self._display = []
        self._options.clear()
        self._revealed = False
        self._chosen = ""
        self._feedback = ""
        self._feedback_kind = ""
        self._status = ""
        self._error = False

    def _top_token(self) -> str:
        if not self._base:
            return ""
        return max(self._base, key=lambda item: item[1])[0]

    def _rebuild(self) -> None:
        entries = apply_temperature(self._base, self._temperature)
        if self._mode == "quiz":
            entries = shuffle_for_quiz(entries, self._quiz_seed)
        else:
            entries = sorted(entries, key=lambda item: item[1], reverse=True)
        self._display = entries
        top = plain_token(self._top_token())
        visible = self._mode == "explore" or self._revealed
        self._options.clear()
        for token, prob in entries:
            clean = plain_token(token)
            self._options.append(
                {
                    "token": clean,
                    "prob": prob,
                    "probText": f"{round(prob * 100)}%",
                    "isTop": visible and clean == top,
                    "isChosen": self._revealed and clean == self._chosen,
                }
            )

    def _on_dictated(self, text: str) -> None:
        if self._closed:
            return
        self._text = append_word(self._text, text)
        self._invalidate()
        self._status = "Fale mais ou toque em Prever próxima."
        self.changed.emit()

    def _on_voice_state(self, recording: bool, transcribing: bool, label: str) -> None:
        if self._closed:
            return
        self._recording = recording
        self._transcribing = transcribing
        if label and not recording:
            self._status = label
        self.changed.emit()
