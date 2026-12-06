"""Segmentação sem Qt (modules/segmentar_imagem/logic.py): regiões, toque e erros."""

import cv2
import numpy as np
import pytest

from modules.segmentar_imagem.logic import (
    SegmentationError,
    render_overlay,
    segment_at_point,
    segment_automatic,
)
from ui import theme


def jpeg(frame):
    ok, buffer = cv2.imencode(".jpg", frame)
    assert ok
    return buffer.tobytes()


def decode(data):
    frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    assert frame is not None
    return frame


def two_blocks():
    frame = np.zeros((160, 220, 3), np.uint8)
    frame[:, :110] = (220, 80, 40)
    frame[:, 110:] = (40, 120, 220)
    return frame


def test_segmentacao_automatica_em_regioes():
    frame = two_blocks()
    result = segment_automatic(jpeg(frame))
    assert result.mode == "local"
    assert 1 <= len(result.regions) <= 5
    assert all(region.label.startswith("Região ") for region in result.regions)
    assert all(region.color_hex.startswith("#") for region in result.regions)
    assert abs(sum(region.area_pct for region in result.regions) - 100) < 0.5
    assert decode(result.overlay_jpeg).shape == frame.shape
    assert decode(result.mask_jpeg).shape == frame.shape


def test_modelo_onnx_usa_nomes_em_portugues():
    labels = np.zeros((1, 32, 32), np.int64)
    labels[:, :, :16] = 8
    labels[:, :, 16:] = 15

    class Input:
        name = "input"
        shape = [1, 32, 32, 3]
        type = "tensor(uint8)"

    class Session:
        def get_inputs(self):
            return [Input()]

        def run(self, _outputs, _feed):
            return [labels]

    result = segment_automatic(jpeg(two_blocks()), Session())
    assert result.mode == "onnx"
    assert {region.label for region in result.regions} == {"Gato", "Pessoa"}
    assert abs(sum(region.area_pct for region in result.regions) - 100) < 0.5


def test_toque_no_centro_destaca_objeto():
    frame = np.full((120, 120, 3), 240, np.uint8)
    cv2.circle(frame, (60, 60), 28, (40, 40, 220), -1)
    result = segment_at_point(jpeg(frame), 0.5, 0.5)
    assert result.mode == "ponto"
    assert [region.label for region in result.regions] == ["Objeto selecionado", "Fundo"]
    assert result.regions[0].area_pct > 0
    assert abs(sum(region.area_pct for region in result.regions) - 100) < 0.2
    assert decode(result.overlay_jpeg).shape == frame.shape


@pytest.mark.parametrize(("x", "y"), [(0.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
def test_toque_nas_bordas_e_aceito(x, y):
    result = segment_at_point(jpeg(two_blocks()), x, y)
    assert result.regions[0].label == "Objeto selecionado"


@pytest.mark.parametrize(("x", "y"), [(-0.1, 0.5), (0.5, 1.1)])
def test_toque_fora_da_imagem_recusa(x, y):
    with pytest.raises(SegmentationError, match="imagem"):
        segment_at_point(jpeg(two_blocks()), x, y)


def test_imagem_invalida_explica_o_problema():
    with pytest.raises(SegmentationError, match="foto"):
        segment_automatic(b"isto nao e um jpeg")


def test_render_overlay_devolve_foto_e_mascara():
    frame = np.zeros((20, 20, 3), np.uint8)
    mask = np.ones((20, 20), np.uint8)
    overlay, mask_jpeg = render_overlay(frame, mask, [theme.BLUE])
    assert decode(overlay).shape == frame.shape
    value = theme.BLUE.lstrip("#")
    expected = tuple(int(value[index : index + 2], 16) for index in (4, 2, 0))
    assert np.allclose(decode(mask_jpeg)[10, 10], expected, atol=3)


def test_cor_da_legenda_bate_com_a_mascara_pintada():
    frame = np.zeros((160, 220, 3), np.uint8)
    frame[:, :150] = (220, 80, 40)
    frame[:, 150:] = (40, 120, 220)
    result = segment_automatic(jpeg(frame))
    mask = decode(result.mask_jpeg).reshape(-1, 3).astype(np.int16)
    painted = []
    for region in result.regions:
        value = region.color_hex.lstrip("#")
        expected = np.array([int(value[index : index + 2], 16) for index in (4, 2, 0)])
        distance = np.linalg.norm(mask - expected, axis=1)
        painted.append(int((distance < 40).sum()))
    assert painted[0] > painted[1] > 0
    assert painted[0] > sum(painted[1:])
