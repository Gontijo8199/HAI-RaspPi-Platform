"""Controller e ciclo de vida do módulo Difusão, sem QML."""

import asyncio

import pytest
from fakes import FakeLLM, FakeRecorder, FakeServices
from qthelpers import until

from api.llm_client import LLMError
from modules.difusao.controller import DiffusionController
from modules.difusao.logic import PRESETS, TOTAL_STEPS
from modules.difusao.module import DiffusionModule
from ui import images

pytestmark = pytest.mark.usefixtures("qapp")


def make(llm="default", services=None):
    services = services or FakeServices()
    if llm == "default":
        llm = services.llm
    tasks = []

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = DiffusionController("Como funciona a Difusão", lambda: None, services, llm, spawn)
    return controller, tasks, services


def test_estado_inicial_comeca_no_ruido():
    controller, _tasks, _services = make()
    assert controller.title == "Como funciona a Difusão"
    assert controller.totalSteps == TOTAL_STEPS
    assert controller.step == 0
    assert controller.noisePct == 100
    assert controller.currentImage.startswith("image://")
    assert controller.activePrompt == PRESETS[0]["prompt"]
    assert len(controller.presets) == 4
    assert controller.canGenerateCustom
    assert not controller.playing and not controller.busy and not controller.error
    assert controller.micLabel == "🎤 Falar"
    controller.close()


def test_escolher_preset_troca_a_cena_e_mantem_so_doze_quadros():
    controller, _tasks, _services = make()
    first = controller.currentImage
    controller.selectPreset("foguete")
    assert controller.activePrompt == PRESETS[1]["prompt"]
    assert controller.currentImage != first
    assert controller.step == 0
    assert images.stored() == TOTAL_STEPS
    controller.selectPreset("castelo")
    assert images.stored() == TOTAL_STEPS
    controller.close()
    assert images.stored() == 0


def test_passos_avancam_voltam_e_respeitam_os_limites():
    controller, _tasks, _services = make()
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
    controller, _tasks, _services = make()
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


async def test_gerar_cena_propria_usa_a_ia_e_monta_os_quadros():
    llm = FakeLLM()
    controller, tasks, _services = make(llm)
    controller.setPromptText("um dragão de bicicleta")
    controller.generateCustom("um dragão de bicicleta")
    assert controller.busy and not controller.playing
    await asyncio.gather(*tasks)
    assert llm.image_prompts == ["um dragão de bicicleta"]
    assert not controller.busy and not controller.error
    assert controller.activePrompt == "um dragão de bicicleta"
    assert controller.step == 0
    assert "Pronto" in controller.status
    assert images.stored() == TOTAL_STEPS
    controller.close()
    assert images.stored() == 0


async def test_prompt_vazio_e_recusado_sem_chamar_a_ia():
    llm = FakeLLM()
    controller, tasks, _services = make(llm)
    controller.generateCustom("   ")
    assert controller.error and tasks == [] and llm.image_prompts == []
    controller.close()


async def test_erro_da_ia_vira_aviso_legivel():
    controller, tasks, _services = make(FakeLLM(error=LLMError("Limite de uso da IA atingido.")))
    controller.generateCustom("gato")
    await asyncio.gather(*tasks)
    assert controller.error and "Limite" in controller.status
    assert not controller.busy
    controller.close()


def test_sem_chave_o_modulo_continua_offline():
    services = FakeServices()
    services.llm = None
    module = DiffusionModule(services)
    assert module.unavailable_reason() is None
    assert module.id == "difusao" and module.uses_speech

    controller, tasks, _services = make(llm=None)
    assert not controller.canGenerateCustom
    assert services.recorders == []
    controller.toggleMic()
    controller.generateCustom("gato")
    assert controller.error and tasks == []
    controller.close()


def test_microfone_indisponivel_mostra_o_motivo_na_tela():
    services = FakeServices()
    services.make_recorder = lambda: FakeRecorder(fail_open=True)
    controller, _tasks, _services = make(services=services)
    assert "microfone" in controller.status.lower()
    assert controller.error
    assert not controller.micEnabled
    controller.close()


async def test_prompt_gigante_e_truncado_no_campo_e_na_ia():
    llm = FakeLLM()
    controller, tasks, _services = make(llm)
    long_prompt = "a" * 300
    controller.setPromptText(long_prompt)
    assert len(controller.promptText) == 200
    controller.generateCustom(long_prompt)
    await asyncio.gather(*tasks)
    assert len(llm.image_prompts[0]) == 200
    assert len(controller.activePrompt) == 200
    controller.close()


async def test_ditado_preenche_o_prompt():
    services = FakeServices()
    controller, tasks, services = make()
    assert services.recorders[0].opened == 1

    controller.toggleMic()
    assert controller.recording and controller.micLabel == "⏹ Parar"
    controller.toggleMic()
    assert controller.micLabel == "Transcrevendo…"
    await asyncio.gather(*tasks)

    assert services.asr.calls == 1
    assert controller.promptText == services.asr.text
    assert not controller.recording
    await controller.shutdown()
    assert services.recorders[0].closed == 1


async def test_modulo_entra_e_sai_liberando_microfone_e_quadros():
    services = FakeServices()
    module = DiffusionModule(services)
    controller = await module.enter(lambda: None)
    assert module.controller is controller
    assert images.stored() == TOTAL_STEPS
    await module.exit()
    assert module.controller is None
    assert images.stored() == 0
    assert services.recorders[0].closed == 1


async def test_chamadas_depois_de_close_sao_ignoradas():
    calls = []
    tasks = []
    services = FakeServices()

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = DiffusionController(
        "Como funciona a Difusão", lambda: calls.append(1), services, services.llm, spawn
    )
    step = controller.step
    controller.close()
    controller.selectPreset("foguete")
    controller.nextStep()
    controller.prevStep()
    controller.setStep(5)
    controller.togglePlay()
    controller.generateCustom("gato")
    controller.setPromptText("abc")
    controller.toggleMic()
    controller.back()

    assert calls == [] and tasks == []
    assert controller.currentImage == ""
    assert controller.step == step
    assert controller.promptText == ""
    assert not controller.playing and not controller.recording
    await controller.shutdown()
