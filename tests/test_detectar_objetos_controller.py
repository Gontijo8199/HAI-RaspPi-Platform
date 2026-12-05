"""Controller do módulo Detectar objetos com câmera e detector de mentira."""

import asyncio

from fakes import FakeCamera, _image
from qthelpers import until

from modules.detectar_objetos.controller import ObjectDetectorController
from modules.detectar_objetos.detector import DetectorError
from modules.detectar_objetos.logic import Detection
from ui import images


class FakeDetector:
    def __init__(self, detections=None, error=None):
        self.detections = (
            list(detections)
            if detections is not None
            else [
                Detection("Pessoa", 0.9, 5, 5, 20, 20, "#2563eb"),
                Detection("Garrafa", 0.6, 5, 20, 15, 28, "#15803d"),
            ]
        )
        self.error = error
        self.calls: list[float] = []

    def detect(self, jpeg, conf_threshold=0.45):
        self.calls.append(conf_threshold)
        if self.error is not None:
            raise self.error
        kept = [det for det in self.detections if det.confidence >= conf_threshold]
        return jpeg, kept


class BlockingLive:
    def __init__(self, gate):
        self.gate = gate
        self.closed = 0

    async def open(self):
        await self.gate.wait()

    async def frame(self):
        await asyncio.sleep(0)
        return _image(1)

    async def close(self):
        self.closed += 1


class BlockingCamera(FakeCamera):
    def __init__(self, gate):
        super().__init__()
        self.gate = gate

    def live(self):
        self.lives.append(BlockingLive(self.gate))
        return self.lives[-1]


def make(camera=None, detector=None):
    tasks = []
    detector = detector or FakeDetector()

    async def get_detector():
        if isinstance(detector, Exception):
            raise detector
        return detector

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = ObjectDetectorController(
        "Detectar objetos", lambda: None, camera or FakeCamera(), get_detector, spawn
    )
    return controller, tasks, detector


async def run(tasks):
    await asyncio.gather(*tasks)
    tasks.clear()


async def test_detecta_foto_unica_e_resume_os_objetos():
    camera = FakeCamera()
    c, tasks, detector = make(camera)
    assert c.status and not c.error

    c.detectOnce()
    assert c.busy
    await run(tasks)
    assert camera.count == 1
    assert not c.busy and not c.error
    assert detector.calls == [0.5]
    assert c.photo.startswith("image://")
    assert c.totalCount == 2
    assert [(r["label"], r["count"]) for r in c.detections.rows] == [
        ("Pessoa", 1),
        ("Garrafa", 1),
    ]
    c.close()
    assert images.stored() == 0


async def test_detecta_usando_o_quadro_da_previa():
    camera = FakeCamera()
    c, tasks, detections = make(camera)
    c.start()
    await until(lambda: c.live)
    c.detectOnce()
    await until(lambda: c.totalCount == 2 and not c.busy)
    assert camera.count == 0
    c.close()
    await asyncio.gather(*tasks)
    assert camera.lives[0].closed == 1 and images.stored() == 0


async def test_tempo_real_analisa_quadros_e_para_ao_desligar():
    camera = FakeCamera()
    c, tasks, detector = make(camera)
    c.start()
    await until(lambda: c.live)

    c.toggleRealtime()
    assert c.realtime
    await until(lambda: detector.calls and c.totalCount == 2)

    c.toggleRealtime()
    assert not c.realtime and c.totalCount == 0
    c.close()
    await asyncio.gather(*tasks)
    assert images.stored() == 0


async def test_limiar_novo_detecta_de_novo():
    c, tasks, detector = make()
    c.detectOnce()
    await run(tasks)
    assert detector.calls == [0.5]

    c.setThreshold(0.3)
    assert c.threshold == 0.3
    await run(tasks)
    assert len(detector.calls) == 2 and detector.calls[-1] == 0.3

    c.setThreshold(2.0)
    assert c.threshold == 1.0
    await run(tasks)
    assert detector.calls[-1] == 1.0 and c.totalCount == 0
    c.close()


async def test_limiar_ignorado_durante_deteccao_unica():
    camera = FakeCamera()
    camera.gate = asyncio.Event()
    c, tasks, detector = make(camera)
    c.detectOnce()
    assert c.busy
    c.setThreshold(0.3)
    assert c.threshold == 0.5
    camera.gate.set()
    await run(tasks)
    assert detector.calls == [0.5]
    c.close()


async def test_limiar_aceito_no_tempo_real():
    c, tasks, detector = make()
    c.start()
    await until(lambda: c.live)
    c.toggleRealtime()
    await until(lambda: detector.calls)
    c.setThreshold(0.3)
    assert c.threshold == 0.3
    await until(lambda: 0.3 in detector.calls)
    c.toggleRealtime()
    c.close()
    await asyncio.gather(*tasks)


async def test_nao_captura_enquanto_a_previa_esta_abrindo():
    gate = asyncio.Event()
    camera = BlockingCamera(gate)
    c, tasks, detector = make(camera)
    c.start()
    await asyncio.sleep(0)
    c.detectOnce()
    await asyncio.sleep(0.05)
    assert camera.count == 0 and detector.calls == []

    gate.set()
    await until(lambda: detector.calls and c.totalCount == 2)
    assert camera.count == 0
    c.close()
    await asyncio.gather(*tasks)


async def test_modelo_ausente_vira_aviso():
    error = DetectorError("Rode python -m modules.detectar_objetos.detector --download")
    c, tasks, _ = make(detector=error)
    c.detectOnce()
    await run(tasks)
    assert c.error and "--download" in c.status
    assert not c.busy
    c.close()


async def test_erro_da_camera_vira_aviso():
    c, tasks, detector = make(FakeCamera(fail=True))
    c.detectOnce()
    await run(tasks)
    assert c.error and "câmera" in c.status
    assert not c.busy and detector.calls == []
    c.close()


async def test_previa_com_falha_nao_impede_a_foto_por_toque():
    c, tasks, detector = make(FakeCamera(live_fail=True))
    c.start()
    await run(tasks)
    assert c.error and "Sem prévia" in c.status and not c.live

    c.detectOnce()
    await run(tasks)
    assert detector.calls and c.totalCount == 2 and not c.error
    c.close()
    assert images.stored() == 0


async def test_depois_de_fechar_ignora_tudo():
    camera = FakeCamera()
    camera.gate = asyncio.Event()
    c, tasks, _ = make(camera)
    c.detectOnce()
    await asyncio.sleep(0)
    c.close()
    camera.gate.set()
    await run(tasks)
    assert c.totalCount == 0 and c.photo == ""

    c.detectOnce()
    c.toggleRealtime()
    c.setThreshold(0.3)
    assert tasks == []
    assert images.stored() == 0


async def test_back_chama_o_retorno_so_antes_de_fechar():
    calls = []
    controller = None

    async def get_detector():
        return FakeDetector()

    def spawn(coro):
        coro.close()

    controller = ObjectDetectorController(
        "Detectar", lambda: calls.append(1), FakeCamera(), get_detector, spawn
    )
    controller.back()
    controller.close()
    controller.back()
    assert calls == [1]
