"""Lógica do módulo Ler escrita manual: traço, pré-processamento e previsões."""

import numpy as np

from modules.escrita_manual.logic import (
    GRID_SIZE,
    format_predictions,
    paint_stroke,
    preprocess_mnist,
    softmax,
)


def test_paint_stroke_pinta_um_segmento_grosso_e_suave():
    grid = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    paint_stroke(grid, 0.2, 0.5, 0.8, 0.5)

    assert grid.max() > 0.8
    assert grid[0, 0] == 0.0
    middle = int(round(0.5 * (GRID_SIZE - 1)))
    assert grid[middle, 6:23].sum() > 5
    assert ((grid > 0.0) & (grid < 1.0)).any()


def test_paint_stroke_de_um_toque_pinta_um_ponto():
    grid = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    paint_stroke(grid, 0.5, 0.5, 0.5, 0.5)

    assert grid[14, 14] > 0.8
    assert int((grid > 0.0).sum()) < 20


def test_preprocess_mnist_de_grade_vazia_nao_tem_tinta():
    result = preprocess_mnist(np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32))

    assert result.shape == (1, 1, GRID_SIZE, GRID_SIZE)
    assert result.dtype == np.float32
    assert result.max() == 0.0


def test_preprocess_mnist_centraliza_digito_deslocado_no_canto():
    grid = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    paint_stroke(grid, 0.08, 0.1, 0.08, 0.3)

    result = preprocess_mnist(grid)[0, 0]
    ys, xs = np.indices(result.shape)
    mass = result.sum()
    center_y = (ys * result).sum() / mass
    center_x = (xs * result).sum() / mass
    occupied = np.argwhere(result > 0.05)
    height = occupied[:, 0].max() - occupied[:, 0].min() + 1
    width = occupied[:, 1].max() - occupied[:, 1].min() + 1

    assert abs(center_y - (GRID_SIZE - 1) / 2) <= 1.5
    assert abs(center_x - (GRID_SIZE - 1) / 2) <= 1.5
    assert height <= 22 and width <= 22
    assert result.max() == 1.0


def test_softmax_soma_um_e_preserva_a_ordem():
    probs = softmax(np.array([2.0, 1.0, 0.0], dtype=np.float32))

    assert np.isclose(probs.sum(), 1.0)
    assert probs[0] > probs[1] > probs[2]


def test_softmax_nao_transborda_com_logits_grandes():
    probs = softmax(np.array([1000.0, 1000.0], dtype=np.float32))

    assert np.isclose(probs.sum(), 1.0)
    assert np.allclose(probs, [0.5, 0.5])


def test_format_predictions_marca_so_o_vencedor():
    probs = np.full(10, 0.05, dtype=np.float32)
    probs[7] = 0.55
    rows = format_predictions(probs)

    assert [row["digit"] for row in rows] == [str(digit) for digit in range(10)]
    assert [row["digit"] for row in rows if row["winner"]] == ["7"]
    assert all(isinstance(row["confidence"], float) for row in rows)
    assert np.isclose(sum(row["confidence"] for row in rows), probs.sum())
