"""
Detector de objetos YOLOv8n (ONNX) no onnxruntime, rodando localmente.

O modelo (≈13 MB) é baixado automaticamente na primeira execução com internet;
`--download` força o download.

Falhas (modelo ausente, onnxruntime faltando, foto que não decodifica) viram
DetectorError, com mensagem legível para a tela.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from modules.detectar_objetos.logic import Detection, decode_yolo_output, draw_detections
from vision.model_downloader import ModelDownloadError, ensure_model, should_download

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "yolov8n.onnx"
MODEL_URL = "https://huggingface.co/Kalray/yolov8/resolve/main/yolov8n.onnx"


class DetectorError(RuntimeError):
    """O detector não pôde ser carregado ou usado. A mensagem vai para a tela."""


class ObjectDetector:
    def __init__(self, path: Path = MODEL_PATH, auto_download: bool | None = None):
        if should_download(path, MODEL_PATH, auto_download):
            try:
                ensure_model(path, MODEL_URL)
            except ModelDownloadError as exc:
                raise DetectorError(str(exc)) from exc
        if not path.exists():
            raise DetectorError(
                "O modelo de objetos não está disponível. Confira a conexão com a "
                "internet na primeira execução do aplicativo."
            )
        try:
            import onnxruntime as ort

            self._session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        except Exception as exc:
            raise DetectorError(f"Não consegui carregar o modelo de objetos ({exc}).") from exc
        spec = self._session.get_inputs()[0]
        self._input = spec.name
        try:
            self._size = int(spec.shape[2])
        except (TypeError, ValueError):
            self._size = 640

    def detect(self, jpeg: bytes, conf_threshold: float = 0.45) -> tuple[bytes, list[Detection]]:
        """Foto com as caixas desenhadas e a lista de detecções. Bloqueante."""
        import cv2

        frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            raise DetectorError("Não consegui ler a foto.")
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (self._size, self._size), interpolation=cv2.INTER_AREA)
        x = (rgb.astype(np.float32) / 255.0).transpose(2, 0, 1)[np.newaxis]
        try:
            outputs = self._session.run(None, {self._input: x})
        except Exception as exc:
            raise DetectorError(f"Não consegui detectar objetos ({exc}).") from exc
        output = outputs[0] if len(outputs) == 1 else tuple(outputs)
        height, width = frame.shape[:2]
        detections = decode_yolo_output(output, width, height, self._size, conf_threshold)
        return draw_detections(jpeg, detections), detections


def _download(path: Path = MODEL_PATH) -> None:
    print(f"Baixando {MODEL_URL}")
    ensure_model(path, MODEL_URL)


def _main() -> None:
    parser = argparse.ArgumentParser(description="Modelo do módulo Detectar objetos")
    parser.add_argument("--download", action="store_true", help="Baixa o modelo (≈13 MB).")
    args = parser.parse_args()
    if args.download:
        _download()
    detector = ObjectDetector()
    spec = detector._session.get_inputs()[0]
    print(f"OK: entrada {spec.name} {spec.shape}")


if __name__ == "__main__":
    _main()
