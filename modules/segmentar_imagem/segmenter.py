"""
Segmentador de imagem: usa o modelo ONNX quando ele foi baixado e, sem ele,
cai no modo local do OpenCV sem travar o módulo.

O modelo (≈8 MB) é baixado automaticamente na primeira execução com internet;
`--download` força o download.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from modules.segmentar_imagem.logic import SegmentationResult, segment_automatic
from vision.model_downloader import ModelDownloadError, ensure_model, should_download

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "deeplabv3_mobilenetv3.onnx"
MODEL_URL = (
    "https://huggingface.co/ketiswp/google-coral-DeepLabV3-MobileNetV2-1.0-PascalVOC"
    "-fp32-onnx/resolve/main/model.onnx"
)


class ImageSegmenter:
    def __init__(self, path: Path = MODEL_PATH, auto_download: bool | None = None):
        self._session = None
        self.has_onnx_model = False
        if should_download(path, MODEL_PATH, auto_download):
            try:
                ensure_model(path, MODEL_URL)
            except ModelDownloadError:
                pass
        if path.exists():
            try:
                import onnxruntime as ort

                self._session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
                self.has_onnx_model = True
            except Exception:
                self._session = None

    def segment(self, jpeg: bytes) -> SegmentationResult:
        """Segmentação semântica com o modelo ou por regiões no OpenCV."""
        return segment_automatic(jpeg, self._session)


def _download(path: Path = MODEL_PATH) -> None:
    print(f"Baixando {MODEL_URL}")
    ensure_model(path, MODEL_URL)


def _main() -> None:
    parser = argparse.ArgumentParser(description="Modelo do módulo Segmentar imagem")
    parser.add_argument("--download", action="store_true", help="Baixa o modelo (≈8 MB).")
    args = parser.parse_args()
    if args.download:
        _download()
    segmenter = ImageSegmenter()
    mode = "ONNX" if segmenter.has_onnx_model else "regiões locais (OpenCV)"
    print(f"OK: modo {mode}")


if __name__ == "__main__":
    _main()
