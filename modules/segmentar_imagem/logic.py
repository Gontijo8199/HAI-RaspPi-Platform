"""
Segmentação de imagem sem Qt: regiões coloridas automáticas e objeto sob o dedo.

O modo local (K-means + componentes conectados) funciona offline em qualquer
Raspberry Pi; o modo ONNX, quando o modelo foi baixado, troca os nomes por
classes semânticas do PASCAL VOC em português.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from ui import theme

VOC_LABELS = [
    "Fundo",
    "Avião",
    "Bicicleta",
    "Pássaro",
    "Barco",
    "Garrafa",
    "Ônibus",
    "Carro",
    "Gato",
    "Cadeira",
    "Vaca",
    "Mesa",
    "Cachorro",
    "Cavalo",
    "Moto",
    "Pessoa",
    "Planta",
    "Ovelha",
    "Sofá",
    "Trem",
    "TV",
]
_PALETTE = [
    theme.BLUE,
    theme.GREEN,
    theme.RED,
    theme.MUTED,
    theme.BLUE_DARK,
    theme.GREEN_DARK,
    theme.RED_DARK,
]
_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
_MAX_SIDE = 320


class SegmentationError(ValueError):
    """A foto não pôde ser lida ou o toque saiu da imagem."""


@dataclass(frozen=True)
class SegmentRegion:
    label: str
    color_hex: str
    area_pct: float


@dataclass(frozen=True)
class SegmentationResult:
    overlay_jpeg: bytes
    mask_jpeg: bytes
    regions: list[SegmentRegion]
    mode: str


def segment_automatic(jpeg: bytes, onnx_session=None) -> SegmentationResult:
    """Segmenta a foto inteira: modelo ONNX quando houver, regiões locais senão."""
    frame = _decode(jpeg)
    if onnx_session is not None:
        try:
            return _segment_onnx(frame, onnx_session)
        except Exception:
            pass
    return _segment_local(frame)


def segment_at_point(jpeg: bytes, norm_x: float, norm_y: float) -> SegmentationResult:
    """Destaca o objeto sob o toque, num recorte de até 320 px (rápido no Pi)."""
    if not (0.0 <= norm_x <= 1.0 and 0.0 <= norm_y <= 1.0):
        raise SegmentationError("Toque dentro da imagem.")
    frame = _decode(jpeg)
    height, width = frame.shape[:2]
    small = _resize(frame)
    sh, sw = small.shape[:2]
    x = min(sw - 1, max(0, int(norm_x * (sw - 1))))
    y = min(sh - 1, max(0, int(norm_y * (sh - 1))))

    box_w = max(8, int(sw * 0.45))
    box_h = max(8, int(sh * 0.45))
    x0 = min(max(0, x - box_w // 2), max(0, sw - box_w))
    y0 = min(max(0, y - box_h // 2), max(0, sh - box_h))
    x1 = min(sw - 1, x0 + box_w)
    y1 = min(sh - 1, y0 + box_h)

    mask = np.full((sh, sw), cv2.GC_BGD, np.uint8)
    mask[y0:y1, x0:x1] = cv2.GC_PR_FGD
    cv2.circle(mask, (x, y), max(2, min(sh, sw) // 40), cv2.GC_FGD, -1)
    try:
        cv2.grabCut(
            small,
            mask,
            (x0, y0, x1 - x0, y1 - y0),
            np.zeros((1, 65), np.float64),
            np.zeros((1, 65), np.float64),
            3,
            cv2.GC_INIT_WITH_MASK,
        )
    except cv2.error:
        pass

    foreground = np.isin(mask, [cv2.GC_FGD, cv2.GC_PR_FGD]).astype(np.uint8)
    foreground = _largest_component(foreground)
    if not foreground.any():
        foreground = _fallback_circle((sh, sw), x, y)

    mask_full = cv2.resize(foreground, (width, height), interpolation=cv2.INTER_NEAREST)
    overlay, mask_jpeg = render_overlay(frame, mask_full, [theme.BLUE], alpha=0.2)
    area = round(100.0 * float(mask_full.mean()), 1)
    regions = [
        SegmentRegion("Objeto selecionado", theme.BLUE, max(0.0, area)),
        SegmentRegion("Fundo", theme.MUTED, max(0.0, round(100.0 - area, 1))),
    ]
    return SegmentationResult(overlay, mask_jpeg, regions, "ponto")


def render_overlay(
    frame_bgr: np.ndarray, mask: np.ndarray, palette: list[str], alpha: float = 0.55
) -> tuple[bytes, bytes]:
    """Devolve (foto com regiões coloridas, máscara colorida) em JPEG.

    `mask` é um mapa de rótulos: 0 fica escurecido, 1..n recebe palette[n-1].
    """
    if frame_bgr is None or mask is None:
        raise SegmentationError("Não consegui ler a foto.")
    if mask.shape[:2] != frame_bgr.shape[:2]:
        mask = cv2.resize(mask, frame_bgr.shape[1::-1], interpolation=cv2.INTER_NEAREST)
    frame = frame_bgr.astype(np.float32)
    overlay = frame * 0.5
    mask_image = np.zeros_like(frame_bgr)
    for label in np.unique(mask):
        label = int(label)
        if label == 0:
            continue
        color = np.array(_hex_to_bgr(palette[(label - 1) % len(palette)]), dtype=np.float32)
        region = mask == label
        overlay[region] = frame[region] * (1.0 - alpha) + color * alpha
        mask_image[region] = color.astype(np.uint8)
    return _encode(overlay.astype(np.uint8)), _encode(mask_image)


def _segment_local(frame: np.ndarray) -> SegmentationResult:
    height, width = frame.shape[:2]
    small = _resize(frame)
    small = cv2.bilateralFilter(small, 9, 75, 75)
    sh, sw = small.shape[:2]

    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
    pixels = lab.reshape(-1, 3)
    colors = min(5, max(2, len(np.unique(small.reshape(-1, 3), axis=0))))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    _, labels, centers = cv2.kmeans(pixels, colors, None, criteria, 1, cv2.KMEANS_PP_CENTERS)
    labels = cv2.medianBlur(labels.reshape(sh, sw).astype(np.uint8), 5)
    labels = _merge_similar(labels, centers) + 1

    cleaned = _keep_main_components(labels, sh * sw)
    if cleaned.any():
        labels = cleaned

    mask_full = cv2.resize(labels, (width, height), interpolation=cv2.INTER_NEAREST)
    counts = np.bincount(labels.ravel())
    present = [(int(label), int(counts[label])) for label in np.unique(labels) if label != 0]
    present.sort(key=lambda item: item[1], reverse=True)
    total = sum(count for _, count in present) or 1
    remap = np.zeros(256, np.uint8)
    regions = []
    for index, (label, count) in enumerate(present, start=1):
        remap[label] = index
        regions.append(
            SegmentRegion(
                f"Região {index}",
                _PALETTE[(index - 1) % len(_PALETTE)],
                round(100.0 * count / total, 1),
            )
        )
    mask_full = remap[mask_full]
    overlay, mask_jpeg = render_overlay(frame, mask_full, _PALETTE)
    return SegmentationResult(overlay, mask_jpeg, regions, "local")


def _segment_onnx(frame: np.ndarray, session) -> SegmentationResult:
    spec = session.get_inputs()[0]
    shape = list(spec.shape)
    height, width = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    if len(shape) == 4 and shape[-1] == 3:
        side = int(shape[1]) if isinstance(shape[1], int) else 513
        inp = cv2.resize(rgb, (side, side), interpolation=cv2.INTER_AREA)
        feed = inp[np.newaxis]
        if "uint8" not in spec.type:
            feed = (feed.astype(np.float32) / 255.0 - _MEAN) / _STD
    elif len(shape) == 4:
        side_h = int(shape[2]) if isinstance(shape[2], int) else 513
        side_w = int(shape[3]) if isinstance(shape[3], int) else 513
        inp = cv2.resize(rgb, (side_w, side_h), interpolation=cv2.INTER_AREA)
        feed = ((inp.astype(np.float32) / 255.0 - _MEAN) / _STD).transpose(2, 0, 1)[np.newaxis]
    else:
        raise SegmentationError("O modelo de segmentação tem um formato inesperado.")

    output = np.asarray(session.run(None, {spec.name: feed})[0])
    if output.ndim == 4:
        axis = -1 if output.shape[-1] == len(VOC_LABELS) else 0
        labels = np.argmax(output[0], axis=axis)
    elif output.ndim == 3:
        labels = output[0]
    else:
        labels = output
    labels = cv2.resize(labels.astype(np.uint8), (width, height), interpolation=cv2.INTER_NEAREST)

    counts = np.bincount(labels.ravel(), minlength=len(VOC_LABELS))
    present = [(int(label), int(counts[label])) for label in np.unique(labels)]
    present.sort(key=lambda item: item[1], reverse=True)
    total = sum(count for _, count in present) or 1
    remap = np.zeros(256, np.uint8)
    regions = []
    for index, (label, count) in enumerate(present, start=1):
        remap[label] = index
        name = VOC_LABELS[label] if label < len(VOC_LABELS) else f"Classe {label}"
        regions.append(
            SegmentRegion(
                name, _PALETTE[(index - 1) % len(_PALETTE)], round(100.0 * count / total, 1)
            )
        )
    overlay, mask_jpeg = render_overlay(frame, remap[labels], _PALETTE)
    return SegmentationResult(overlay, mask_jpeg, regions, "onnx")


def _merge_similar(labels: np.ndarray, centers: np.ndarray) -> np.ndarray:
    count = len(centers)
    group = list(range(count))

    def root(index: int) -> int:
        while group[index] != index:
            index = group[index]
        return index

    for i in range(count):
        for j in range(i + 1, count):
            if float(np.linalg.norm(centers[i] - centers[j])) < 40.0:
                group[root(j)] = root(i)
    roots = {
        value: index for index, value in enumerate(dict.fromkeys(root(i) for i in range(count)))
    }
    mapping = np.array([roots[root(i)] for i in range(count)], dtype=np.uint8)
    return mapping[labels]


def _keep_main_components(labels: np.ndarray, total: int) -> np.ndarray:
    cleaned = np.zeros_like(labels)
    for label in np.unique(labels):
        if label == 0:
            continue
        components, comp_labels, stats, _ = cv2.connectedComponentsWithStats(
            (labels == label).astype(np.uint8), connectivity=8
        )
        kept = [
            index
            for index in range(1, components)
            if stats[index, cv2.CC_STAT_AREA] >= max(12, total * 0.005)
        ]
        if kept:
            cleaned[np.isin(comp_labels, kept)] = label
    return cleaned if (cleaned > 0).mean() >= (labels > 0).mean() * 0.6 else labels


def _largest_component(mask: np.ndarray) -> np.ndarray:
    if not mask.any():
        return mask
    components, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if components <= 1:
        return mask
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return (labels == largest).astype(np.uint8)


def _fallback_circle(shape: tuple[int, int], x: int, y: int) -> np.ndarray:
    mask = np.zeros(shape, np.uint8)
    radius = max(10, min(shape) // 8)
    cv2.circle(mask, (x, y), radius, 1, -1)
    return mask


def _resize(frame: np.ndarray) -> np.ndarray:
    height, width = frame.shape[:2]
    scale = _MAX_SIDE / max(height, width)
    if scale >= 1.0:
        return frame
    return cv2.resize(
        frame, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA
    )


def _decode(jpeg: bytes) -> np.ndarray:
    frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise SegmentationError("Não consegui ler a foto.")
    return frame


def _encode(frame: np.ndarray) -> bytes:
    ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        raise SegmentationError("Não consegui preparar a imagem segmentada.")
    return buffer.tobytes()


def _hex_to_bgr(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    red, green, blue = (int(value[index : index + 2], 16) for index in (0, 2, 4))
    return blue, green, red
