"""
Regra do módulo "Ler escrita manual": grade 28×28, traço e pré-processamento.

Sem Qt: o controller pinta os traços do dedo ou do mouse na mesma grade que a
rede MNIST enxerga, e o classificador recebe o dígito centralizado e suavizado.
"""

from __future__ import annotations

import numpy as np

GRID_SIZE = 28
BOX_SIZE = 20
INK_THRESHOLD = 0.05


def softmax(logits: np.ndarray) -> np.ndarray:
    """Probabilidades (somam 1) de um vetor de logits."""
    values = np.asarray(logits, dtype=np.float32)
    values = values - np.max(values)
    exp = np.exp(values)
    return exp / np.sum(exp)


def paint_stroke(
    grid: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    radius: float = 1.6,
) -> None:
    """Pinta um segmento suave na grade, com coordenadas normalizadas em [0, 1]."""
    size = grid.shape[0]
    length = np.hypot(x1 - x0, y1 - y0) * size
    steps = max(1, int(np.ceil(length * 2)))
    for t in np.linspace(0.0, 1.0, steps + 1):
        x = (x0 + (x1 - x0) * t) * (size - 1)
        y = (y0 + (y1 - y0) * t) * (size - 1)
        _paint_dot(grid, x, y, radius)


def preprocess_mnist(grid: np.ndarray) -> np.ndarray:
    """Dígito centralizado em 28×28, no formato (1, 1, 28, 28) float32 do MNIST."""
    image = _crop(np.asarray(grid, dtype=np.float32))
    if image is None:
        return np.zeros((1, 1, GRID_SIZE, GRID_SIZE), dtype=np.float32)

    height, width = image.shape
    scale = BOX_SIZE / max(height, width)
    new_height = max(1, int(round(height * scale)))
    new_width = max(1, int(round(width * scale)))
    resized = _resize(image, new_height, new_width)

    canvas = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    top = (GRID_SIZE - new_height) // 2
    left = (GRID_SIZE - new_width) // 2
    canvas[top : top + new_height, left : left + new_width] = resized
    canvas = _center_by_mass(canvas)
    canvas = _blur(canvas)

    peak = float(canvas.max())
    if peak > 0.0:
        canvas = canvas / peak
    return np.clip(canvas, 0.0, 1.0).astype(np.float32)[np.newaxis, np.newaxis]


def format_predictions(probs: np.ndarray) -> list[dict[str, object]]:
    """Uma linha por dígito para as barras da tela, com o vencedor marcado."""
    values = np.asarray(probs, dtype=np.float32)
    best = int(np.argmax(values)) if values.size else -1
    return [
        {"digit": str(digit), "confidence": float(value), "winner": digit == best}
        for digit, value in enumerate(values)
    ]


def _paint_dot(grid: np.ndarray, x: float, y: float, radius: float) -> None:
    size = grid.shape[0]
    left = max(0, int(np.floor(x - radius)))
    right = min(size, int(np.ceil(x + radius)) + 1)
    top = max(0, int(np.floor(y - radius)))
    bottom = min(size, int(np.ceil(y + radius)) + 1)
    if left >= right or top >= bottom:
        return
    ys = np.arange(top, bottom, dtype=np.float32) - y
    xs = np.arange(left, right, dtype=np.float32) - x
    weights = 1.0 - (ys[:, np.newaxis] ** 2 + xs[np.newaxis, :] ** 2) / (radius * radius)
    np.maximum(
        grid[top:bottom, left:right],
        np.clip(weights, 0.0, 1.0),
        out=grid[top:bottom, left:right],
    )


def _crop(grid: np.ndarray) -> np.ndarray | None:
    ink = grid > INK_THRESHOLD
    if not ink.any():
        return None
    rows = np.flatnonzero(ink.any(axis=1))
    cols = np.flatnonzero(ink.any(axis=0))
    return grid[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1]


def _resize(image: np.ndarray, height: int, width: int) -> np.ndarray:
    source_height, source_width = image.shape
    ys = np.linspace(0.0, source_height - 1, height)
    xs = np.linspace(0.0, source_width - 1, width)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, source_height - 1)
    x1 = np.minimum(x0 + 1, source_width - 1)
    wy = (ys - y0)[:, np.newaxis]
    wx = (xs - x0)[np.newaxis, :]
    top = image[y0][:, x0] * (1.0 - wx) + image[y0][:, x1] * wx
    bottom = image[y1][:, x0] * (1.0 - wx) + image[y1][:, x1] * wx
    return top * (1.0 - wy) + bottom * wy


def _center_by_mass(canvas: np.ndarray) -> np.ndarray:
    ys, xs = np.indices(canvas.shape, dtype=np.float32)
    total = float(canvas.sum())
    if total <= 0.0:
        return canvas
    center_y = float((ys * canvas).sum() / total)
    center_x = float((xs * canvas).sum() / total)
    shift_y = int(round((GRID_SIZE - 1) / 2 - center_y))
    shift_x = int(round((GRID_SIZE - 1) / 2 - center_x))
    if shift_y == 0 and shift_x == 0:
        return canvas

    shifted = np.zeros_like(canvas)
    dst_top = max(0, shift_y)
    dst_bottom = min(GRID_SIZE, GRID_SIZE + shift_y)
    src_top = max(0, -shift_y)
    src_bottom = src_top + (dst_bottom - dst_top)
    dst_left = max(0, shift_x)
    dst_right = min(GRID_SIZE, GRID_SIZE + shift_x)
    src_left = max(0, -shift_x)
    src_right = src_left + (dst_right - dst_left)
    shifted[dst_top:dst_bottom, dst_left:dst_right] = canvas[src_top:src_bottom, src_left:src_right]
    return shifted


def _blur(canvas: np.ndarray) -> np.ndarray:
    kernel = np.array([[1.0, 2.0, 1.0], [2.0, 4.0, 2.0], [1.0, 2.0, 1.0]], dtype=np.float32) / 16.0
    padded = np.pad(canvas, 1, mode="constant")
    result = np.zeros_like(canvas)
    for dy in range(3):
        for dx in range(3):
            result += kernel[dy, dx] * padded[dy : dy + GRID_SIZE, dx : dx + GRID_SIZE]
    return result
