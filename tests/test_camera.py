import sys
import types

import cv2
import numpy as np
import pytest

from vision import camera as camera_mod
from vision.camera import (
    CameraCapture,
    CameraError,
    _csi_camera_num,
    _encode_jpeg,
    _open_capture,
    _PiCamera,
)


@pytest.fixture(autouse=True)
def _sem_cache_csi(monkeypatch):
    """A detecção da câmera CSI é cacheada no processo: cada teste começa do zero.
    E nunca usa o picamera2 real (no Pi abriria a câmera de verdade)."""
    monkeypatch.setitem(sys.modules, "picamera2", None)
    _csi_camera_num.cache_clear()
    yield
    _csi_camera_num.cache_clear()


def _frame(height=720, width=1280):
    gradiente = np.linspace(0, 255, width, dtype=np.uint8)
    return np.repeat(np.tile(gradiente, (height, 1))[:, :, None], 3, axis=2)


class FakeCap:
    """Substitui cv2.VideoCapture: entrega os frames dados e depois falha."""

    def __init__(self, frames=(), opened=True):
        self._frames = list(frames)
        self._opened = opened
        self.reads = 0
        self.released = False

    def isOpened(self):
        return self._opened

    def read(self):
        self.reads += 1
        if self._frames:
            return True, self._frames.pop(0)
        return False, None

    def release(self):
        self.released = True


@pytest.fixture
def fake_open(monkeypatch):
    """Instala um FakeCap como resultado de _open_capture e o devolve."""

    def _install(cap):
        monkeypatch.setattr("vision.camera._open_capture", lambda *_a, **_k: cap)
        return cap

    return _install


def _decode(jpeg: bytes):
    return cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)


class TestEncodeJpeg:
    def test_reduz_mantendo_proporcao(self):
        data, width, height = _encode_jpeg(_frame(720, 1280), max_side=640, quality=85)

        assert data[:2] == b"\xff\xd8"  # assinatura JPEG
        assert (width, height) == (640, 360)
        assert _decode(data).shape[:2] == (360, 640)

    def test_nao_amplia_imagem_pequena(self):
        _data, width, height = _encode_jpeg(_frame(240, 320), max_side=1024, quality=85)

        assert (width, height) == (320, 240)

    def test_qualidade_menor_gera_arquivo_menor(self):
        alto, _, _ = _encode_jpeg(_frame(), max_side=1024, quality=95)
        baixo, _, _ = _encode_jpeg(_frame(), max_side=1024, quality=30)

        assert len(baixo) < len(alto)


class TestCapture:
    async def test_captura_e_devolve_jpeg_reduzido(self, fake_open):
        cap = fake_open(FakeCap([_frame()] * 3))
        camera = CameraCapture(warmup_frames=2, max_side=640)

        image = await camera.capture()

        assert image.mime_type == "image/jpeg"
        assert image.data[:2] == b"\xff\xd8"
        assert (image.width, image.height) == (640, 360)
        assert cap.reads == 3  # 2 de aquecimento + 1 final
        assert cap.released is True

    async def test_usa_o_ultimo_frame_bom_se_faltar_frame(self, fake_open):
        cap = fake_open(FakeCap([_frame()] * 2))  # só 2 frames para 5 leituras
        camera = CameraCapture(warmup_frames=4)

        image = await camera.capture()

        assert image.width > 0
        assert cap.released is True

    async def test_camera_que_nao_abre_lanca_e_libera(self, fake_open):
        cap = fake_open(FakeCap(opened=False))

        with pytest.raises(CameraError, match="abrir a câmera"):
            await CameraCapture(device="/dev/video9").capture()

        assert cap.released is True

    async def test_camera_sem_frames_lanca(self, fake_open):
        cap = fake_open(FakeCap([]))

        with pytest.raises(CameraError, match="nenhum frame"):
            await CameraCapture(warmup_frames=1).capture()

        assert cap.released is True

    async def test_grava_em_disco_so_com_save_dir(self, fake_open, tmp_path):
        fake_open(FakeCap([_frame()] * 2))
        image = await CameraCapture(warmup_frames=1, save_dir=tmp_path / "fotos").capture()

        assert image.path is not None
        assert image.path.read_bytes() == image.data

    async def test_sem_save_dir_nada_vai_para_o_disco(self, fake_open, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        fake_open(FakeCap([_frame()] * 2))

        image = await CameraCapture(warmup_frames=1).capture()

        assert image.path is None
        assert list(tmp_path.iterdir()) == []

    async def test_falha_ao_gravar_nao_derruba_a_captura(self, fake_open, tmp_path):
        arquivo = tmp_path / "ocupado"
        arquivo.write_text("x")  # save_dir apontando para um arquivo → mkdir falha
        fake_open(FakeCap([_frame()] * 2))

        image = await CameraCapture(warmup_frames=1, save_dir=arquivo).capture()

        assert image.path is None
        assert image.data


class TestProbe:
    def test_probe_true_quando_abre(self, fake_open):
        cap = fake_open(FakeCap([_frame()]))

        assert CameraCapture().probe() is True
        assert cap.released is True

    def test_probe_false_quando_nao_abre(self, fake_open):
        fake_open(FakeCap(opened=False))

        assert CameraCapture().probe() is False


class TestSemOpenCV:
    def test_open_capture_sem_cv2_lanca_camera_error(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "cv2", None)  # força ImportError

        with pytest.raises(CameraError, match="OpenCV"):
            _open_capture(0, 640, 480)

    def test_probe_sem_cv2_retorna_false(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "cv2", None)

        assert CameraCapture().probe() is False


class FakePicamera2:
    """Substitui picamera2.Picamera2: entrega quadros falsos."""

    cameras = [
        {"Model": "uvc", "Id": "/base/axi/usb@480000/uvc", "Num": 0},
        {"Model": "ov5647", "Id": "/base/axi/i2c@80000/ov5647@36", "Num": 1},
    ]
    fail_open = False
    instances: list = []

    def __init__(self, num):
        if self.fail_open:
            raise RuntimeError("Device or resource busy")
        self.num = num
        self.closed = 0
        self.config = None
        self.metadata_reads = 0
        self.instances.append(self)

    @classmethod
    def global_camera_info(cls):
        return cls.cameras

    def create_video_configuration(self, main, controls):
        return {"main": main, "controls": controls}

    def capture_metadata(self):
        self.metadata_reads += 1
        return {"AeLocked": self.metadata_reads >= 3}  # converge no 3º quadro

    def configure(self, config):
        self.config = config

    def start(self):
        pass

    def capture_array(self):
        return _frame(480, 640)

    def close(self):
        self.closed += 1


@pytest.fixture
def picamera2(monkeypatch):
    """Instala um módulo picamera2 falso e devolve a classe Picamera2 dele."""
    fake = type("Picamera2", (FakePicamera2,), {"instances": [], "fail_open": False})
    monkeypatch.setitem(sys.modules, "picamera2", types.SimpleNamespace(Picamera2=fake))
    return fake


class TestCameraCSI:
    def test_escolhe_a_csi_e_ignora_webcam_usb(self, picamera2):
        assert _csi_camera_num() == 1

    def test_so_webcam_usb_nao_conta_como_csi(self, picamera2):
        picamera2.cameras = picamera2.cameras[:1]

        assert _csi_camera_num() is None

    def test_sem_picamera2_cai_no_opencv(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "picamera2", None)  # força ImportError
        sentinela = object()
        monkeypatch.setattr(camera_mod, "_open_opencv", lambda *_a: sentinela)

        assert _csi_camera_num() is None
        assert _open_capture(0, 640, 480) is sentinela

    def test_abre_le_e_fecha_a_csi(self, picamera2):
        cap = _open_capture(0, 1280, 720)

        assert isinstance(cap, _PiCamera)
        assert cap.isOpened()
        cam = picamera2.instances[0]
        assert cam.num == 1
        assert cam.config["main"] == {"size": (1280, 720), "format": "RGB888"}
        # exposição até 100 ms e espera a auto-exposição convergir antes do 1º quadro
        assert cam.config["controls"]["FrameDurationLimits"] == (33_333, 100_000)
        assert cam.metadata_reads == 3
        ok, frame = cap.read()
        assert ok and frame.shape == (480, 640, 3)
        cap.release()
        cap.release()  # idempotente
        assert cam.closed == 1
        assert cap.read() == (False, None)

    async def test_csi_ocupada_vira_camera_error(self, picamera2):
        _csi_camera_num()  # detecta antes de a câmera "ficar ocupada"
        picamera2.fail_open = True

        with pytest.raises(CameraError, match="câmera CSI"):
            await CameraCapture(device=0).capture()

    async def test_capture_e_live_pela_csi(self, picamera2):
        camera = CameraCapture(warmup_frames=1, max_side=320)

        image = await camera.capture()
        assert (image.width, image.height) == (320, 240)

        live = camera.live(max_side=160)
        await live.open()
        frame = await live.frame()
        await live.close()
        assert (frame.width, frame.height) == (160, 120)
        assert [cam.closed for cam in picamera2.instances] == [1, 1]

    def test_falha_do_picamera2_aparece_na_mensagem(self, monkeypatch):
        quebrado = types.ModuleType("picamera2")

        def __getattr__(name):
            raise ValueError("numpy.dtype size changed")

        quebrado.__getattr__ = __getattr__
        monkeypatch.setitem(sys.modules, "picamera2", quebrado)
        monkeypatch.setattr(camera_mod, "_open_opencv", lambda *_a: FakeCap(opened=False))

        with pytest.raises(CameraError, match="numpy.dtype size changed"):
            CameraCapture()._capture_sync()
