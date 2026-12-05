"""
Ditado por voz reutilizável para telas com um campo de texto e um botão de
microfone. A tela só recebe o texto pronto e o estado a exibir.

A gravação usa o microfone do módulo (VoiceRecorder) e a transcrição usa o
Whisper compartilhado, os mesmos serviços do chat. Resultados que chegam
depois de close() são descartados.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Coroutine
from typing import TYPE_CHECKING, Any

from stt.recorder import has_speech

if TYPE_CHECKING:
    from core.services import Services

logger = logging.getLogger(__name__)


class VoiceDictation:
    """Grava, detecta silêncio e transcreve sob demanda.

    Parâmetros
    ----------
    services : Services
        Serviços compartilhados (make_recorder/get_asr).
    spawn : callable
        Agenda uma tarefa assíncrona no event loop do módulo.
    on_text : callable
        Recebe o texto transcrito.
    on_state_changed : callable
        Recebe (gravando, transcrevendo, rótulo ou erro).
    """

    def __init__(
        self,
        services: Services,
        spawn: Callable[[Coroutine[Any, Any, None]], None],
        on_text: Callable[[str], None],
        on_state_changed: Callable[[bool, bool, str], None],
    ):
        self.available = True
        self.reason = ""
        self._services = services
        self._spawn = spawn
        self._on_text = on_text
        self._on_state = on_state_changed
        self._recorder: Any = None
        self._busy = False
        self._closed = False

    def open(self) -> None:
        """Prepara o microfone; sem ele o ditado fica indisponível."""
        if self._closed or self._recorder is not None:
            return
        try:
            self._recorder = self._services.make_recorder()
            self._recorder.open()
        except Exception as exc:
            self._recorder = None
            self.available = False
            self.reason = str(exc) or "Microfone indisponível."
            logger.warning("Ditado por voz indisponível: %s", type(exc).__name__)
        self._notify(False, False, self.reason)

    def toggle(self) -> None:
        """Alterna entre gravar e parar; ao parar, transcreve em segundo plano."""
        if self._closed or not self.available or self._recorder is None or self._busy:
            return
        if self._recorder.recording:
            self._busy = True
            self._notify(False, True, "Transcrevendo…")
            self._spawn(self._finish())
            return
        try:
            self._recorder.start()
        except Exception as exc:
            self._notify(False, False, str(exc) or "Não consegui abrir o microfone.")
            return
        self._notify(True, False, "Gravando… toque para parar.")

    async def close(self) -> None:
        """Descarta a gravação e fecha o microfone. Idempotente."""
        if self._closed:
            return
        self._closed = True
        recorder, self._recorder = self._recorder, None
        if recorder is not None:
            try:
                if recorder.recording:
                    await recorder.discard()
                await recorder.close()
            except Exception as exc:
                logger.debug("Erro ao fechar o microfone do ditado: %s", type(exc).__name__)
        self._busy = False

    async def _finish(self) -> None:
        recorder = self._recorder
        try:
            audio = await recorder.stop()
            if self._closed:
                return
            if audio is None or not has_speech(audio):
                self._notify(False, False, "Não ouvi nada. Fale perto do microfone.")
                return
            asr = await self._services.get_asr()
            text = await asr.transcribe(audio, recorder.sample_rate)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if not self._closed:
                logger.error("Falha no ditado por voz: %s", type(exc).__name__)
                self._notify(False, False, "Não consegui transcrever o áudio. Tente de novo.")
            return
        finally:
            self._busy = False
        if self._closed:
            return
        text = text.strip()
        if not text:
            self._notify(False, False, "Não ouvi nada. Fale perto do microfone.")
            return
        self._on_text(text)
        self._notify(False, False, "")

    def _notify(self, recording: bool, transcribing: bool, label: str) -> None:
        self._on_state(recording, transcribing, label)
