"""Modelo MNIST real e download do arquivo (sem rede nos testes)."""

import io

import numpy as np
import pytest

from modules.escrita_manual.classifier import MODEL_PATH, DigitClassifier, _download
from modules.escrita_manual.logic import CANVAS_SIZE, paint_stroke


def _draw(digit: int) -> np.ndarray:
    grid = np.zeros((CANVAS_SIZE, CANVAS_SIZE), dtype=np.float32)

    def line(points):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            paint_stroke(grid, x0, y0, x1, y1)

    if digit == 0:
        angles = np.linspace(0.0, 2.0 * np.pi, 40)
        line([(0.5 + 0.24 * np.cos(a), 0.5 + 0.34 * np.sin(a)) for a in angles])
    elif digit == 1:
        line([(0.5, 0.12), (0.5, 0.88)])
        line([(0.38, 0.2), (0.5, 0.12)])
    elif digit == 7:
        line([(0.26, 0.2), (0.74, 0.2), (0.42, 0.88)])
    elif digit == 8:
        angles = np.linspace(0.0, 2.0 * np.pi, 30)
        line([(0.5 + 0.2 * np.cos(a), 0.31 + 0.16 * np.sin(a)) for a in angles])
        line([(0.5 + 0.22 * np.cos(a), 0.67 + 0.18 * np.sin(a)) for a in angles])
    else:
        raise ValueError(digit)
    return grid


def test_download_salva_no_caminho_final(tmp_path, monkeypatch):
    target = tmp_path / "mnist-12.onnx"

    def fake_urlopen(url, *, timeout, context):
        return io.BytesIO(b"onnx")

    monkeypatch.setattr("vision.model_downloader.urllib.request.urlopen", fake_urlopen)
    _download(target)

    assert target.read_bytes() == b"onnx"
    assert not target.with_suffix(".part").exists()


@pytest.mark.skipif(not MODEL_PATH.exists(), reason="modelo não baixado")
@pytest.mark.parametrize("digit", [0, 1, 7, 8])
def test_modelo_real_reconhece_digito_sintetico(digit):
    probs = DigitClassifier().predict(_draw(digit))

    assert probs.shape == (10,)
    assert np.isclose(probs.sum(), 1.0)
    assert int(np.argmax(probs)) == digit
    assert probs[digit] > 0.5
