"""Regra do módulo Difusão: cronograma, cenas, quadros JPEG e descrição."""

import cv2
import numpy as np
import pytest

from modules.difusao.logic import (
    PRESETS,
    TOTAL_STEPS,
    build_denoising_frames,
    cosine_alpha_bars,
    decode_image_bytes,
    render_preset_image,
    step_description,
)


def _decode(jpeg: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert image is not None
    return image


def _high_frequency(image: np.ndarray) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float64)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def test_cronograma_cosseno_cresce_de_ruido_a_imagem_limpa():
    bars = cosine_alpha_bars()
    assert len(bars) == TOTAL_STEPS
    assert bars[0] < 0.01
    assert bars[-1] == pytest.approx(1.0)
    assert all(later > earlier for earlier, later in zip(bars, bars[1:]))


@pytest.mark.parametrize("preset", PRESETS, ids=[preset["id"] for preset in PRESETS])
def test_cada_preset_renderiza_uma_cena_colorida(preset):
    image = render_preset_image(preset["id"])
    assert image.shape == (320, 320, 3)
    assert image.dtype == np.uint8
    assert float(image.std()) > 25
    small = render_preset_image(preset["id"], size=160)
    assert small.shape == (160, 160, 3)


def test_preset_desconhecido_e_recusado():
    with pytest.raises(ValueError, match="desconhecida"):
        render_preset_image("nao-existe")


def test_quadros_comecam_no_ruido_e_terminam_na_imagem_limpa():
    clean = render_preset_image("coelho")
    frames = build_denoising_frames(clean)
    assert len(frames) == TOTAL_STEPS

    decoded = [_decode(frame) for frame in frames]
    assert all(image.shape == (320, 320, 3) for image in decoded)

    last_diff = np.mean(np.abs(decoded[-1].astype(np.float32) - clean.astype(np.float32)))
    assert last_diff < 5.0
    assert _high_frequency(decoded[0]) > _high_frequency(decoded[-1]) * 2

    distances = [
        float(np.mean(np.abs(image.astype(np.float32) - clean.astype(np.float32))))
        for image in decoded
    ]
    assert distances[0] > distances[-1] * 5
    assert all(later <= earlier + 1.0 for earlier, later in zip(distances, distances[1:]))


def test_semente_muda_o_ruido_inicial():
    clean = render_preset_image("coelho")
    assert build_denoising_frames(clean, seed=1)[0] != build_denoising_frames(clean, seed=2)[0]


def test_descricao_conta_o_ruido_e_a_fase():
    first_noise, first_hint = step_description(0)
    assert first_noise == 100
    assert first_hint == "Começo: só ruído aleatório."

    last_noise, last_hint = step_description(TOTAL_STEPS - 1)
    assert last_noise == 0
    assert "Detalhes" in last_hint

    noises = [step_description(step)[0] for step in range(TOTAL_STEPS)]
    assert all(later <= earlier for earlier, later in zip(noises, noises[1:]))
    assert step_description(999)[0] == 0


def test_decode_aceita_png_e_recusa_lixo():
    image = render_preset_image("gato")
    ok, buffer = cv2.imencode(".png", image)
    assert ok
    decoded = decode_image_bytes(buffer.tobytes(), size=160)
    assert decoded.shape == (160, 160, 3)
    with pytest.raises(ValueError, match="ler a imagem"):
        decode_image_bytes(b"isto nao e uma imagem")
