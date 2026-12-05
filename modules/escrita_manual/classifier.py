"""
Classificador de dígitos: o MNIST oficial (ONNX) rodando no onnxruntime.

O modelo (≈26 KB) é baixado automaticamente na primeira execução com internet;
`--download` força o download.

Modelo ausente ou onnxruntime sem suporte viram DigitModelError, com mensagem
legível para a tela.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from modules.escrita_manual.logic import preprocess_mnist, softmax
from vision.model_downloader import ModelDownloadError, ensure_model, should_download

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "mnist-12.onnx"
MODEL_URL = (
    "https://github.com/onnx/models/raw/main/validated/vision/classification/"
    "mnist/model/mnist-12.onnx"
)


class DigitModelError(RuntimeError):
    """O modelo não pôde ser carregado ou usado. A mensagem vai para a tela."""


class DigitClassifier:
    def __init__(self, path: Path = MODEL_PATH, auto_download: bool | None = None):
        if should_download(path, MODEL_PATH, auto_download):
            try:
                ensure_model(path, MODEL_URL)
            except ModelDownloadError as exc:
                raise DigitModelError(str(exc)) from exc
        if not path.exists():
            raise DigitModelError(
                "O modelo de escrita manual não está disponível. Confira a conexão "
                "com a internet na primeira execução do aplicativo."
            )
        try:
            import onnxruntime as ort

            self._session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        except Exception as exc:
            raise DigitModelError(
                f"Não consegui carregar o modelo de escrita manual ({exc})."
            ) from exc
        self._input = self._session.get_inputs()[0].name

    def predict(self, grid: np.ndarray) -> np.ndarray:
        """Probabilidades (0–9, somam 1) para o desenho da grade. Bloqueante."""
        logits = self._session.run(None, {self._input: preprocess_mnist(grid)})[0][0]
        return softmax(np.asarray(logits, dtype=np.float32))


def _download(path: Path = MODEL_PATH) -> None:
    print(f"Baixando {MODEL_URL}")
    ensure_model(path, MODEL_URL)


def _main() -> None:
    parser = argparse.ArgumentParser(description="Modelo do módulo Ler escrita manual")
    parser.add_argument("--download", action="store_true", help="Baixa o modelo (≈26 KB).")
    args = parser.parse_args()
    if args.download:
        _download()
    DigitClassifier()
    print(f"OK: modelo carregado de {MODEL_PATH}")


if __name__ == "__main__":
    _main()
