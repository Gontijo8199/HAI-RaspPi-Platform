"""Regra do módulo Difusão: cronograma, cenas, trajetórias e descrição."""

import json

import cv2
import numpy as np
import pytest

from modules.difusao.logic import (
    BUNDLED_PRESETS,
    TOTAL_STEPS,
    build_denoising_frames,
    cosine_alpha_bars,
    discover_presets,
    load_trajectory_frames,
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


def _write_frame(path, color=128) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image = np.full((64, 64, 3), color, dtype=np.uint8)
    extension = path.suffix or ".jpg"
    ok, buffer = cv2.imencode(extension, image)
    assert ok
    path.write_bytes(buffer.tobytes())


def _write_frames(folder, count, mixed=False):
    paths = []
    for index in range(count):
        extension = ".png" if mixed and index % 2 else ".jpg"
        path = folder / f"step_{index:02d}{extension}"
        _write_frame(path, color=index * 20)
        paths.append(path)
    return tuple(paths)


def test_cronograma_cosseno_cresce_de_ruido_a_imagem_limpa():
    bars = cosine_alpha_bars()
    assert len(bars) == TOTAL_STEPS
    assert bars[0] < 0.01
    assert bars[-1] == pytest.approx(1.0)
    assert all(later > earlier for earlier, later in zip(bars, bars[1:]))


@pytest.mark.parametrize("preset", BUNDLED_PRESETS, ids=[preset.id for preset in BUNDLED_PRESETS])
def test_cada_preset_renderiza_uma_cena_colorida(preset):
    image = render_preset_image(preset.id)
    assert image.shape == (320, 320, 3)
    assert image.dtype == np.uint8
    assert float(image.std()) > 25
    small = render_preset_image(preset.id, size=160)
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


def test_descricao_com_um_unico_passo_mostra_a_imagem_limpa():
    assert step_description(0, 1) == (0, "Detalhes finais limpos!")


@pytest.mark.parametrize("total", [6, 10, 16])
def test_descricao_acompanha_qualquer_quantidade_de_passos(total):
    assert step_description(0, total)[0] == 100
    assert step_description(total - 1, total)[0] == 0
    noises = [step_description(step, total)[0] for step in range(total)]
    assert all(later <= earlier for earlier, later in zip(noises, noises[1:]))
    assert "Detalhes" in step_description(total - 1, total)[1]


def test_sem_pasta_de_trajetorias_usa_os_quatro_presets_embutidos(tmp_path):
    presets = discover_presets(tmp_path / "nao-existe")
    assert [preset.id for preset in presets] == ["coelho", "foguete", "castelo", "gato"]
    assert all(preset.source == "bundled" and not preset.frame_paths for preset in presets)


def test_manifest_invalido_cai_no_fallback(tmp_path):
    (tmp_path / "manifest.json").write_text("{", encoding="utf-8")
    presets = discover_presets(tmp_path)
    assert len(presets) == 4
    assert {preset.source for preset in presets} == {"bundled"}


def test_discover_presets_le_manifest_e_frames_reais(tmp_path):
    frames = _write_frames(tmp_path / "demo", 6, mixed=True)
    _write_frame(tmp_path / "curta" / "step_00.jpg")
    manifest = [
        {"id": "demo", "title": "Cena real", "prompt": "uma cena real"},
        {"id": "curta", "title": "Curta", "prompt": "curta"},
        {"id": ""},
        "lixo",
    ]
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    presets = discover_presets(tmp_path)

    assert len(presets) == 1
    preset = presets[0]
    assert preset.id == "demo"
    assert preset.title == "Cena real"
    assert preset.prompt == "uma cena real"
    assert preset.source == "precomputed"
    assert preset.frame_paths == frames
    assert len(preset.frame_paths) == 6


def test_load_trajectory_frames_le_os_bytes_do_disco(tmp_path):
    frames = _write_frames(tmp_path / "demo", 6)
    (tmp_path / "manifest.json").write_text(
        json.dumps([{"id": "demo", "title": "Demo", "prompt": "demo"}]), encoding="utf-8"
    )
    preset = discover_presets(tmp_path)[0]

    data = load_trajectory_frames(preset)

    assert data == [path.read_bytes() for path in frames]
    assert len(data) == 6


def test_load_trajectory_frames_desde_o_preset_embutido():
    data = load_trajectory_frames(BUNDLED_PRESETS[0])
    assert len(data) == TOTAL_STEPS
    assert _decode(data[-1]).shape == (320, 320, 3)
