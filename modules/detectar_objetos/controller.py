"""
Estado e ações da tela "Detectar objetos" (Page.qml só lê e chama isto).

A prévia ao vivo alimenta a detecção em tempo real (a cada 0.4 s) ou uma foto
única feita no toque. A prévia e a detecção rodam em tarefas separadas: só o
quadro mais recente é analisado, e um resultado que chegue depois da saída é
ignorado.
"""

from __future__ import annotations

import asyncio
import itertools
from collections.abc import Awaitable, Callable, Coroutine

from PySide6.QtCore import Property, QObject, Signal, Slot

from modules.detectar_objetos.detector import DetectorError
from modules.detectar_objetos.logic import summarize_detections
from ui import images
from ui.models import ListModel
from vision.camera import CameraError

_entries = itertools.count(1)
PREVIEW_INTERVAL_S = 0.1
REALTIME_INTERVAL_S = 0.4


class ObjectDetectorController(QObject):
    changed = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        camera,
        get_detector: Callable[[], Awaitable],
        spawn: Callable[[Coroutine], None],
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._camera = camera
        self._get_detector = get_detector
        self._spawn = spawn
        self._prefix = f"detectar{next(_entries)}-"
        self._shots = itertools.count(1)
        self._detections = ListModel(["label", "count", "confidence", "color"], self)
        self._status = "Aponte a câmera para os objetos e toque em Detectar agora."
        self._error = False
        self._busy = False
        self._realtime = False
        self._threshold = 0.5
        self._photo = ""
        self._photo_key = ""
        self._frame = None
        self._holding = False
        self._generation = 0
        self._preview_started = False
        self._preview_failed = False
        self._preview_opened = asyncio.Event()
        self._closed = False

    def _get_title(self) -> str:
        return self._title

    def _get_detections(self) -> ListModel:
        return self._detections

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_busy(self) -> bool:
        return self._busy

    def _get_realtime(self) -> bool:
        return self._realtime

    def _get_threshold(self) -> float:
        return self._threshold

    def _get_photo(self) -> str:
        return self._photo

    def _get_total_count(self) -> int:
        return sum(int(row["count"]) for row in self._detections.rows)

    def _get_live(self) -> bool:
        return self._frame is not None

    def _get_preview_failed(self) -> bool:
        return self._preview_failed

    title = Property(str, _get_title, constant=True)
    detections = Property(QObject, _get_detections, constant=True)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    busy = Property(bool, _get_busy, notify=changed)
    realtime = Property(bool, _get_realtime, notify=changed)
    threshold = Property(float, _get_threshold, notify=changed)
    photo = Property(str, _get_photo, notify=changed)
    totalCount = Property(int, _get_total_count, notify=changed)
    live = Property(bool, _get_live, notify=changed)
    previewFailed = Property(bool, _get_preview_failed, notify=changed)

    @Slot()
    def detectOnce(self) -> None:
        if self._closed or self._busy or self._realtime:
            return
        self._start_single()

    @Slot()
    def toggleRealtime(self) -> None:
        if self._closed:
            return
        self._realtime = not self._realtime
        self._generation += 1
        if self._realtime:
            self._holding = True
            self._show("Detectando em tempo real…")
            self._spawn(self._realtime_loop(self._generation))
        else:
            self._holding = False
            self._clear()
            if self._frame is not None:
                self._show_photo(self._frame.data)
            self._show("Tempo real desligado. Toque em Detectar agora.")
        self.changed.emit()

    @Slot(float)
    def setThreshold(self, value: float) -> None:
        if self._closed or (self._busy and not self._realtime):
            return
        self._threshold = min(1.0, max(0.0, float(value)))
        self.changed.emit()
        if self._holding and not self._realtime and not self._busy:
            self._start_single()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def start(self) -> None:
        """Liga a prévia ao vivo (o módulo chama ao entrar)."""
        self._preview_started = True
        self._spawn(self._preview())

    def close(self) -> None:
        self._closed = True
        self._realtime = False
        self._generation += 1
        self._frame = None
        self._holding = False
        self._preview_opened.set()
        images.drop(self._prefix)

    def _start_single(self) -> None:
        self._busy = True
        self._holding = True
        self._show("Detectando objetos…")
        self._spawn(self._single())

    async def _single(self) -> None:
        try:
            annotated, detections = await self._detect_frame()
            if self._closed:
                return
            self._apply(annotated, detections)
        except (DetectorError, CameraError) as exc:
            if not self._closed:
                self._holding = False
                self._show(str(exc), error=True)
        finally:
            self._busy = False
            if not self._closed:
                self.changed.emit()

    async def _realtime_loop(self, generation: int) -> None:
        self._busy = True
        try:
            while self._realtime and generation == self._generation and not self._closed:
                try:
                    annotated, detections = await self._detect_frame()
                except (DetectorError, CameraError) as exc:
                    if not self._closed and generation == self._generation:
                        self._realtime = False
                        self._holding = False
                        self._show(str(exc), error=True)
                    return
                if self._closed or not self._realtime or generation != self._generation:
                    return
                self._apply(annotated, detections)
                await asyncio.sleep(REALTIME_INTERVAL_S)
        finally:
            self._busy = False
            if not self._closed:
                self.changed.emit()

    async def _detect_frame(self):
        image = self._frame
        if image is None and self._preview_started:
            await self._preview_opened.wait()
            if self._closed:
                return b"", []
            image = self._frame
        if image is None:
            image = await self._camera.capture()
            if self._closed:
                return b"", []
            self._show_photo(image.data)
        detector = await self._get_detector()
        if self._closed:
            return b"", []
        return await asyncio.to_thread(detector.detect, image.data, self._threshold)

    async def _preview(self) -> None:
        live = self._camera.live()
        try:
            await live.open()
            loop = asyncio.get_running_loop()
            while not self._closed:
                started = loop.time()
                frame = await live.frame()
                if self._closed:
                    break
                self._frame = frame
                self._preview_opened.set()
                if not self._realtime and not self._holding:
                    self._show_photo(frame.data)
                await asyncio.sleep(max(0.0, PREVIEW_INTERVAL_S - (loop.time() - started)))
        except CameraError as exc:
            self._frame = None
            self._preview_failed = True
            if not self._closed:
                self._holding = False
                self._show(
                    f"{exc} Sem prévia: toque em Detectar agora para tirar uma foto.", error=True
                )
        finally:
            self._preview_opened.set()
            await live.close()

    def _apply(self, annotated: bytes, detections) -> None:
        self._show_photo(annotated)
        self._detections.clear()
        for row in summarize_detections(detections):
            self._detections.append(row)
        total = self._get_total_count()
        if total == 0:
            self._show("Nenhum objeto encontrado. Tente outra foto ou baixe a confiança.")
        elif total == 1:
            self._show("1 objeto encontrado.")
        else:
            self._show(f"{total} objetos encontrados.")

    def _clear(self) -> None:
        self._detections.clear()

    def _show_photo(self, data: bytes) -> None:
        old = self._photo_key
        self._photo_key = f"{self._prefix}{next(self._shots)}."
        self._photo = images.put(self._photo_key, data)
        if old:
            images.drop(old)
        self.changed.emit()

    def _show(self, status: str, *, error: bool = False) -> None:
        self._status, self._error = status, error
        self.changed.emit()
