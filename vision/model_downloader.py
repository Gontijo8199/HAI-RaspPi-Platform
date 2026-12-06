"""
Download automático e idempotente dos modelos ONNX usados pelos módulos.

Os modelos não são versionados: na primeira execução com internet eles são
baixados uma vez para models/ e reaproveitados nas execuções seguintes. Falhas
de rede nunca derrubam a aplicação; o módulo afetado avisa na tela.
"""

from __future__ import annotations

import logging
import os
import ssl
import threading
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"


class ModelDownloadError(RuntimeError):
    """O modelo não pôde ser baixado (rede ou URL indisponível)."""


@dataclass(frozen=True)
class ModelSpec:
    name: str
    path: Path
    url: str


MODEL_SPECS: tuple[ModelSpec, ...] = (
    ModelSpec(
        "mobilenetv2",
        MODELS_DIR / "mobilenetv2.onnx",
        "https://github.com/onnx/models/raw/main/validated/vision/classification/"
        "mobilenet/model/mobilenetv2-12.onnx",
    ),
    ModelSpec(
        "deeplabv3_mobilenetv3",
        MODELS_DIR / "deeplabv3_mobilenetv3.onnx",
        "https://huggingface.co/ketiswp/google-coral-DeepLabV3-MobileNetV2-1.0-PascalVOC"
        "-fp32-onnx/resolve/main/model.onnx",
    ),
    ModelSpec(
        "yolov8n",
        MODELS_DIR / "yolov8n.onnx",
        "https://huggingface.co/Kalray/yolov8/resolve/main/yolov8n.onnx",
    ),
    ModelSpec(
        "mnist",
        MODELS_DIR / "mnist-12.onnx",
        "https://github.com/onnx/models/raw/main/validated/vision/classification/"
        "mnist/model/mnist-12.onnx",
    ),
)

DEFAULT_LOCAL_LLM_FILE = "Qwen_Qwen3-1.7B-Q4_K_M.gguf"
DEFAULT_LOCAL_LLM_URL = (
    "https://huggingface.co/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q4_K_M.gguf"
)
LOCAL_LLM_SPEC = ModelSpec("qwen3_1_7b", MODELS_DIR / DEFAULT_LOCAL_LLM_FILE, DEFAULT_LOCAL_LLM_URL)

DEFAULT_LOCAL_TOOL_LLM_FILE = "Qwen_Qwen3-4B-Q4_K_M.gguf"
DEFAULT_LOCAL_TOOL_LLM_URL = (
    "https://huggingface.co/bartowski/Qwen_Qwen3-4B-GGUF/resolve/main/Qwen_Qwen3-4B-Q4_K_M.gguf"
)
LOCAL_TOOL_LLM_SPEC = ModelSpec(
    "qwen3_4b_tools", MODELS_DIR / DEFAULT_LOCAL_TOOL_LLM_FILE, DEFAULT_LOCAL_TOOL_LLM_URL
)

_locks: dict[Path, threading.Lock] = {}
_locks_guard = threading.Lock()


def is_downloaded(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


def should_download(path: Path, default_path: Path, auto_download: bool | None) -> bool:
    """Só o modelo oficial é baixado, e nunca durante os testes."""
    if auto_download is not None:
        return auto_download
    return path == default_path and not os.environ.get("PYTEST_CURRENT_TEST")


def _ssl_context() -> ssl.SSLContext:
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def _lock_for(path: Path) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(path, threading.Lock())


def ensure_model(path: Path, url: str, *, timeout_s: float = 120.0) -> Path:
    """Garante o modelo em disco, baixando para .part antes de trocar o arquivo."""
    if is_downloaded(path):
        return path
    with _lock_for(path):
        if is_downloaded(path):
            return path
        partial = path.with_suffix(".part")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            written = 0
            with urllib.request.urlopen(url, timeout=timeout_s, context=_ssl_context()) as response:
                with open(partial, "wb") as out:
                    while chunk := response.read(1 << 20):
                        out.write(chunk)
                        written += len(chunk)
                expected = getattr(response, "headers", {}).get("Content-Length")
            if written == 0 or (expected and expected.isdigit() and written < int(expected)):
                raise ModelDownloadError(f"Download incompleto de {path.name}.")
            partial.replace(path)
        except Exception as exc:
            partial.unlink(missing_ok=True)
            raise ModelDownloadError(
                f"Não consegui baixar {path.name}: confira a conexão com a internet."
            ) from exc
    logger.info("Modelo disponível: %s", path.name)
    return path


def ensure_all_models(
    specs: Sequence[ModelSpec] = MODEL_SPECS,
    *,
    include_local_llm: bool = True,
    local_llm_spec: ModelSpec = LOCAL_LLM_SPEC,
    local_tool_llm_spec: ModelSpec | None = LOCAL_TOOL_LLM_SPEC,
) -> dict[str, bool]:
    """Baixa o que falta, sem interromper os demais se um modelo falhar."""
    result: dict[str, bool] = {}
    selected = list(specs)
    if include_local_llm:
        selected.append(local_llm_spec)
        if local_tool_llm_spec is not None and local_tool_llm_spec.path != local_llm_spec.path:
            selected.append(local_tool_llm_spec)
    for spec in selected:
        try:
            ensure_model(spec.path, spec.url)
            result[spec.name] = True
        except Exception as exc:
            logger.warning("Modelo %s indisponível (%s).", spec.name, type(exc).__name__)
            result[spec.name] = False
    return result
