"""Controller de Segmentar imagem com câmera de mentira e a lógica real."""

import asyncio

from fakes import FakeCamera
from qthelpers import until

from modules.segmentar_imagem.controller import SegmenterController
from ui import images


def make(camera=None, go_back=None):
    tasks = []

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = SegmenterController(
        "Segmentar", go_back or (lambda: None), camera or FakeCamera(), None, spawn
    )
    return controller, tasks


async def test_previa_foto_regioes_e_modos():
    camera = FakeCamera()
    c, tasks = make(camera)
    c.start()
    await until(lambda: c.live)
    assert c.photo.startswith("image://")
    assert not c.hasPhoto and c.regions.rowCount() == 0

    c.captureAndSegment()
    assert c.busy
    await until(lambda: c.hasPhoto and not c.busy)
    assert not c.error and c.photo.startswith("image://")
    assert c.regions.rowCount() >= 1
    assert abs(sum(row["area"] for row in c.regions.rows) - 100) < 0.5
    assert not c.live
    first = c.photo

    c.setViewMode("mask")
    assert c.viewMode == "mask" and c.photo != first
    c.setViewMode("original")
    assert c.viewMode == "original"
    c.setViewMode("inventado")
    assert c.viewMode == "original"
    assert images.stored() == 1

    c.newPhoto()
    assert not c.hasPhoto and c.regions.rowCount() == 0 and c.viewMode == "overlay"
    assert not c.live
    await until(lambda: c.live)

    c.close()
    await asyncio.gather(*tasks)
    assert camera.lives[0].closed == 1
    assert images.stored() == 0


async def test_toque_na_foto_destaca_o_objeto():
    camera = FakeCamera()
    c, tasks = make(camera)
    c.start()
    await until(lambda: c.live)
    c.captureAndSegment()
    await until(lambda: c.hasPhoto and not c.busy)

    c.segmentAt(0.5, 0.5)
    assert c.busy
    await until(lambda: not c.busy)
    assert [row["label"] for row in c.regions.rows] == ["Objeto selecionado", "Fundo"]
    assert abs(sum(row["area"] for row in c.regions.rows) - 100) < 0.2
    assert c.viewMode == "overlay"

    c.close()
    await asyncio.gather(*tasks)


async def test_toque_sem_foto_pede_uma_foto():
    c, tasks = make()
    c.segmentAt(0.5, 0.5)
    assert c.error and "Tire uma foto" in c.status
    assert tasks == []
    c.close()


async def test_captura_nao_abre_camera_enquanto_prepara():
    camera = FakeCamera()
    c, tasks = make(camera)
    c.start()
    assert c.preparing
    c.captureAndSegment()
    assert not c.busy and camera.count == 0 and len(tasks) == 1
    await until(lambda: c.live and not c.preparing)
    c.close()
    await asyncio.gather(*tasks)


async def test_cancelar_previa_nao_abre_segunda_camera():
    camera = FakeCamera()
    c, tasks = make(camera)
    c.start()
    await until(lambda: c.live)
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await asyncio.sleep(0)
    assert len(camera.lives) == 1
    assert camera.lives[0].closed == 1
    c.close()


async def test_erro_de_camera_vira_aviso_e_o_botao_tenta_de_novo():
    camera = FakeCamera(fail=True, live_fail=True)
    c, tasks = make(camera)
    c.start()
    await until(lambda: c.error and "Sem prévia" in c.status)
    assert not c.live

    c.captureAndSegment()
    await until(lambda: c.error and not c.busy)
    assert "câmera" in c.status
    assert not c.hasPhoto

    c.close()
    await asyncio.gather(*tasks)


async def test_depois_de_fechar_ignora_tudo():
    calls = []
    c, tasks = make(go_back=lambda: calls.append("voltar"))
    c.close()
    c.captureAndSegment()
    c.segmentAt(0.2, 0.2)
    c.setViewMode("mask")
    c.newPhoto()
    c.back()
    assert tasks == [] and c.photo == "" and not c.busy
    assert calls == []
    assert images.stored() == 0
