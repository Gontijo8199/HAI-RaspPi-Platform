"""
Segmentador de imagem: usa o modelo ONNX quando ele foi baixado e, sem ele,
cai no modo local do OpenCV sem travar o módulo.

O modelo não é versionado. Baixe uma vez (≈8 MB, precisa de internet)::

    python -m modules.segmentar_imagem.segmenter --download
"""

from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

from modules.segmentar_imagem.logic import SegmentationResult, segment_automatic

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "deeplabv3_mobilenetv3.onnx"
MODEL_URL = (
    "https://huggingface.co/ketiswp/google-coral-DeepLabV3-MobileNetV2-1.0-PascalVOC"
    "-fp32-onnx/resolve/main/model.onnx"
)


class ImageSegmenter:
    def __init__(self, path: Path = MODEL_PATH):
        self._session = None
        self.has_onnx_model = False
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
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    print(f"Baixando {MODEL_URL}")
    urllib.request.urlretrieve(MODEL_URL, partial)
    partial.replace(path)
    print(f"Salvo em {path}")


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
