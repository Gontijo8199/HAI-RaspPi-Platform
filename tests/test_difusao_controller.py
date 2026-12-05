"""Controller e ciclo de vida do módulo Difusão, sem QML."""

import pytest
from fakes import FakeServices
from qthelpers import until

from modules.difusao.controller import DiffusionController
from modules.difusao.logic import (
    BUNDLED_PRESETS,
    TOTAL_STEPS,
    TrajectoryPreset,
    build_denoising_frames,
    render_preset_image,
)
from modules.difusao.module import DiffusionModule
from ui import images

pytestmark = pytest.mark.usefixtures("qapp")


def make(presets=None, go_back=None):
    controller = DiffusionController(
        "Como funciona a Difusão",
        go_back or (lambda: None),
        list(BUNDLED_PRESETS) if presets is None else presets,
    )
    return controller


def real_preset(tmp_path, count=6):
    frames = build_denoising_frames(render_preset_image("coelho"), steps=count)
    folder = tmp_path / "real"
    folder.mkdir()
    paths = []
    for index, data in enumerate(frames):
        path = folder / f"step_{index:02d}.jpg"
        path.write_bytes(data)
        paths.append(path)
    return TrajectoryPreset("real", "Cena real", "prompt real", "precomputed", tuple(paths))


def test_estado_inicial_comeca_no_ruido():
    controller = make()
    assert controller.title == "Como funciona a Difusão"
    assert controller.totalSteps == TOTAL_STEPS
    assert controller.step == 0
    assert controller.noisePct == 100
    assert controller.currentImage.startswith("image://")
    assert controller.activePrompt == BUNDLED_PRESETS[0].prompt
    assert len(controller.presets) == 4
    assert controller.sourceBadge == "Exemplo local (offline)"
    assert not controller.playing and not controller.error
    controller.close()


def test_escolher_preset_troca_a_cena_e_mantem_so_doze_quadros():
    controller = make()
    first = controller.currentImage
    controller.selectPreset("foguete")
    assert controller.activePrompt == BUNDLED_PRESETS[1].prompt
    assert controller.currentImage != first
    assert controller.step == 0
    assert images.stored() == TOTAL_STEPS
    controller.selectPreset("castelo")
    assert images.stored() == TOTAL_STEPS
    controller.selectPreset("nao-existe")
    assert controller.activePrompt == BUNDLED_PRESETS[2].prompt
    controller.close()
    assert images.stored() == 0


def test_passos_avancam_voltam_e_respeitam_os_limites():
    controller = make()
    controller.nextStep()
    assert controller.step == 1 and controller.noisePct < 100
    controller.prevStep()
    assert controller.step == 0
    controller.setStep(99)
    assert controller.step == TOTAL_STEPS - 1 and controller.noisePct == 0
    controller.setStep(-5)
    assert controller.step == 0
    controller.close()


async def test_animar_avanca_com_o_timer_e_para_no_fim():
    controller = make()
    controller.togglePlay()
    assert controller.playing
    await until(lambda: controller.step >= 1, timeout=2)
    controller.togglePlay()
    assert not controller.playing

    controller.setStep(TOTAL_STEPS - 1)
    controller.togglePlay()
    assert controller.step == 0 and controller.playing
    controller._timer.setInterval(5)
    await until(lambda: controller.step == TOTAL_STEPS - 1, timeout=2)
    await until(lambda: not controller.playing, timeout=2)
    controller.close()


def test_trajetoria_real_do_disco_usa_o_total_de_passos_do_arquivo(tmp_path):
    preset = real_preset(tmp_path, count=6)
    controller = make([preset])
    assert controller.totalSteps == 6
    assert controller.activePrompt == "prompt real"
    assert controller.sourceBadge == "Trajetória real (offline)"
    assert images.stored() == 6
    controller.setStep(5)
    assert controller.step == 5 and controller.noisePct == 0
    controller.nextStep()
    assert controller.step == 5
    controller.close()


def test_quadro_ilegivel_vira_aviso_legivel(tmp_path):
    preset = TrajectoryPreset(
        "ruim",
        "Ruim",
        "prompt",
        "precomputed",
        (tmp_path / "a.jpg", tmp_path / "b.jpg"),
    )
    controller = make([preset])
    assert controller.error
    assert "trajetória" in controller.status
    assert controller.currentImage == ""
    controller.close()


def test_close_para_o_timer_e_limpa_as_imagens():
    controller = make()
    controller.togglePlay()
    assert controller.playing
    controller.close()
    assert not controller.playing
    assert images.stored() == 0
    assert controller.currentImage == ""


def test_chamadas_depois_de_close_sao_ignoradas():
    calls = []
    controller = make(go_back=lambda: calls.append(1))
    step = controller.step
    controller.close()
    controller.selectPreset("foguete")
    controller.nextStep()
    controller.prevStep()
    controller.setStep(5)
    controller.togglePlay()
    controller.back()

    assert calls == []
    assert controller.currentImage == ""
    assert controller.step == step
    assert not controller.playing


async def test_modulo_entra_e_sai_liberando_os_quadros():
    module = DiffusionModule(FakeServices())
    assert module.id == "difusao"
    assert not module.uses_speech
    assert module.unavailable_reason() is None

    controller = await module.enter(lambda: None)
    assert module.controller is controller
    assert images.stored() >= 2
    await module.exit()
    assert module.controller is None
    assert images.stored() == 0
