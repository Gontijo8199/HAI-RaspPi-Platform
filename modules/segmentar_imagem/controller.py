"""
Estado e ações da tela "Segmentar imagem" (Page.qml só lê e chama isto).

Depois da foto, o resultado automático fica em `_result`; tocar na imagem
troca por um destaque do objeto tocado, e os botões de modo reveem a mesma
foto (sobreposta, máscara ou original) sem rodar a segmentação de novo.
"""

from __future__ import annotations

import asyncio
import itertools
from collections.abc import Callable, Coroutine

from PySide6.QtCore import Property, QObject, Signal, Slot

from modules.segmentar_imagem.logic import (
    SegmentationError,
    SegmentationResult,
    segment_at_point,
    segment_automatic,
)
from ui import images
from ui.models import ListModel
from vision.camera import CameraError

_entries = itertools.count(1)
PREVIEW_INTERVAL_S = 0.1


class SegmenterController(QObject):
    changed = Signal()

    def __init__(
        self,
        title: str,
        go_back: Callable[[], None],
        camera,
        segmenter=None,
        spawn: Callable[[Coroutine], None] | None = None,
    ):
        super().__init__()
        self._title = title
        self._go_back = go_back
        self._camera = camera
        self._segment = _segment_function(segmenter)
        self._spawn = spawn or _default_spawn
        self._prefix = f"segmentar{next(_entries)}-"
        self._shots = itertools.count(1)
        self._regions = ListModel(["label", "color", "area"], self)
        self._status = "Ligando a câmera…"
        self._error = False
        self._busy = False
        self._photo = ""
        self._photo_key = ""
        self._original = b""
        self._result: SegmentationResult | None = None
        self._view_mode = "overlay"
        self._frame = None
        self._closed = False
        self._previewing = False
        self._want_preview = False

    def _get_title(self) -> str:
        return self._title

    def _get_status(self) -> str:
        return self._status

    def _get_error(self) -> bool:
        return self._error

    def _get_busy(self) -> bool:
        return self._busy

    def _get_photo(self) -> str:
        return self._photo

    def _get_has_photo(self) -> bool:
        return self._result is not None

    def _get_view_mode(self) -> str:
        return self._view_mode

    def _get_regions(self) -> ListModel:
        return self._regions

    def _get_live(self) -> bool:
        return self._frame is not None and self._result is None

    def _get_preparing(self) -> bool:
        return (
            self._previewing and self._frame is None and self._want_preview and self._result is None
        )

    title = Property(str, _get_title, constant=True)
    status = Property(str, _get_status, notify=changed)
    error = Property(bool, _get_error, notify=changed)
    busy = Property(bool, _get_busy, notify=changed)
    photo = Property(str, _get_photo, notify=changed)
    hasPhoto = Property(bool, _get_has_photo, notify=changed)  # noqa: N815 (nome na QML)
    viewMode = Property(str, _get_view_mode, notify=changed)  # noqa: N815
    regions = Property(QObject, _get_regions, constant=True)
    live = Property(bool, _get_live, notify=changed)
    preparing = Property(bool, _get_preparing, notify=changed)

    @Slot()
    def captureAndSegment(self) -> None:  # noqa: N802 (nome visto pela QML)
        if self._closed or self._busy or self._get_preparing():
            return
        self._busy = True
        self._show("Tirando foto e segmentando…")
        self._spawn(self._capture())

    @Slot(float, float)
    def segmentAt(self, norm_x: float, norm_y: float) -> None:  # noqa: N802
        if self._closed or self._busy:
            return
        if self._result is None or not self._original:
            self._show("Tire uma foto primeiro.", error=True)
            return
        self._busy = True
        self._show("Destacando o objeto tocado…")
        self._spawn(self._point(norm_x, norm_y))

    @Slot(str)
    def setViewMode(self, mode: str) -> None:  # noqa: N802
        if self._closed or self._result is None or mode not in {"overlay", "mask", "original"}:
            return
        if mode == self._view_mode:
            return
        self._view_mode = mode
        self._display(_view_bytes(self._result, self._original, mode))
        self._show(
            {
                "overlay": "Vendo a foto segmentada sobre a original.",
                "mask": "Vendo só a máscara colorida.",
                "original": "Vendo a foto original. Toque em outro modo para comparar.",
            }[mode]
        )

    @Slot()
    def newPhoto(self) -> None:  # noqa: N802
        if self._closed or self._busy:
            return
        self._result = None
        self._original = b""
        self._view_mode = "overlay"
        self._frame = None
        self._regions.clear()
        self._photo = ""
        self._photo_key = ""
        images.drop(self._prefix)
        self._show("Aponte a câmera e toque em Tirar foto e segmentar.")
        self._start_preview()

    @Slot()
    def back(self) -> None:
        if not self._closed:
            self._go_back()

    def start(self) -> None:
        """Liga a prévia ao vivo (o módulo chama ao entrar)."""
        self._start_preview()

    def close(self) -> None:
        self._closed = True
        self._want_preview = False
        self._frame = None
        images.drop(self._prefix)

    async def _capture(self) -> None:
        try:
            if self._frame is not None:
                data = self._frame.data
            else:
                image = await self._camera.capture()
                data = image.data
            if self._closed:
                return
            result = await asyncio.to_thread(self._segment, data)
            if self._closed:
                return
            self._original = data
            self._show_result(result)
        except (CameraError, SegmentationError) as exc:
            if not self._closed:
                self._show(str(exc), error=True)
        except Exception as exc:
            if not self._closed:
                self._show(f"Não consegui segmentar a foto: {exc}", error=True)
        finally:
            self._finish()

    async def _point(self, norm_x: float, norm_y: float) -> None:
        try:
            result = await asyncio.to_thread(segment_at_point, self._original, norm_x, norm_y)
            if self._closed:
                return
            if not result.regions or result.regions[0].area_pct <= 0.0:
                self._show("Toque sobre um objeto.", error=True)
                return
            self._show_result(result)
        except SegmentationError as exc:
            if not self._closed:
                self._show(str(exc), error=True)
        finally:
            self._finish()

    def _show_result(self, result: SegmentationResult) -> None:
        self._result = result
        self._frame = None
        self._view_mode = "overlay"
        self._regions.clear()
        for region in result.regions:
            self._regions.append(
                {"label": region.label, "color": region.color_hex, "area": region.area_pct}
            )
        self._display(result.overlay_jpeg)
        if result.mode == "ponto":
            self._show("Objeto destacado. Toque em outro ponto ou em Nova foto.")
        else:
            how = "com a IA" if result.mode == "onnx" else "em regiões"
            self._show(f"Foto segmentada {how}. Toque na foto para destacar um objeto.")

    async def _preview(self) -> None:
        live = self._camera.live()
        try:
            await live.open()
            loop = asyncio.get_running_loop()
            while not self._closed and self._result is None:
                started = loop.time()
                frame = await live.frame()
                if self._closed or self._result is not None:
                    break
                self._frame = frame
                self._display(frame.data)
                if self._status == "Ligando a câmera…":
                    self._show("Aponte a câmera e toque em Tirar foto e segmentar.")
                await asyncio.sleep(max(0.0, PREVIEW_INTERVAL_S - (loop.time() - started)))
        except CameraError as exc:
            self._frame = None
            self._want_preview = False
            if not self._closed:
                self._show(f"{exc} Sem prévia: o botão tira uma foto a cada toque.", error=True)
        except asyncio.CancelledError:
            self._want_preview = False
            self._frame = None
            raise
        finally:
            await live.close()
            self._previewing = False
            if self._want_preview and not self._closed and self._result is None:
                self._start_preview()

    def _start_preview(self) -> None:
        self._want_preview = True
        if self._closed or self._previewing:
            return
        self._previewing = True
        self.changed.emit()
        self._spawn(self._preview())

    def _display(self, data: bytes) -> None:
        old = self._photo_key
        self._photo_key = f"{self._prefix}{next(self._shots)}."
        self._photo = images.put(self._photo_key, data)
        if old:
            images.drop(old)
        self.changed.emit()

    def _finish(self) -> None:
        self._busy = False
        if not self._closed:
            self.changed.emit()

    def _show(self, status: str, *, error: bool = False) -> None:
        self._status, self._error = status, error
        self.changed.emit()


def _segment_function(segmenter):
    if segmenter is None:
        return segment_automatic
    return segmenter if callable(segmenter) else segmenter.segment


def _view_bytes(result: SegmentationResult, original: bytes, mode: str) -> bytes:
    if mode == "mask":
        return result.mask_jpeg
    if mode == "original":
        return original
    return result.overlay_jpeg


def _default_spawn(coro: Coroutine) -> None:
    asyncio.get_running_loop().create_task(coro)
