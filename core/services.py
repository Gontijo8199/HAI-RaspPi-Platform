"""
Configuração e serviços compartilhados (LLM, TTS, câmera, Whisper).

Os serviços são criados UMA vez por execução e reaproveitados por todos os
módulos — voltar ao menu não recarrega o Whisper nem recria o cliente LLM.
O que é específico de uma atividade (microfone aberto, histórico, fotos)
pertence ao módulo e é liberado na saída dele.

Nenhum serviço abre dispositivo na construção: a câmera abre a cada foto, o
microfone só existe dentro do módulo (make_recorder) e o Whisper carrega na
primeira chamada de get_asr(). Um módulo que não usa esses serviços (ex.:
modules/exemplo) não paga por eles.

Falhas de configuração não derrubam a aplicação: viram mensagens legíveis
(`config_problems`, `llm_problem`) que o menu mostra ao usuário.
"""

from __future__ import annotations

import asyncio
import logging
import os
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tts.speaker import TTSSpeaker
from vision.camera import CameraCapture
from vision.model_downloader import (
    DEFAULT_LOCAL_LLM_FILE,
    DEFAULT_LOCAL_LLM_URL,
    DEFAULT_LOCAL_TOOL_LLM_FILE,
    DEFAULT_LOCAL_TOOL_LLM_URL,
    LOCAL_LLM_SPEC,
    LOCAL_TOOL_LLM_SPEC,
    MODELS_DIR,
    ModelSpec,
    ensure_all_models,
)

if TYPE_CHECKING:
    from stt.recorder import VoiceRecorder
    from stt.whisper_engine import WhisperEngine

logger = logging.getLogger(__name__)

CONFIG_DIR = Path(__file__).parent.parent / "config"
SETTINGS_PATH = CONFIG_DIR / "settings.toml"
SECRETS_PATH = CONFIG_DIR / "secrets.toml"
DOTENV_PATH = CONFIG_DIR.parent / ".env"

DEFAULT_MODEL = "gemini-3-flash-preview"
DEFAULT_FAST_MODEL = "gemini-2.5-flash-lite"
DEFAULT_IMAGE_MODEL = "gemini-2.5-flash-image"
DEFAULT_VERTEX_PROJECT = "gen-lang-client-0575378482"
DEFAULT_VERTEX_LOCATION = "us-central1"


class SpeechUnavailable(RuntimeError):
    """O reconhecimento de voz (Whisper) não pôde ser carregado."""


def _load_dotenv(path: Path) -> dict[str, str]:
    """Lê um .env simples (KEY=VALUE), sem dependência externa."""
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def _read_toml(path: Path, label: str, problems: list[str], *, required: bool = True) -> dict:
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        if required:
            problems.append(f"Arquivo {label} não encontrado.")
    except tomllib.TOMLDecodeError as exc:
        problems.append(f"Arquivo {label} com erro de formatação: {exc}")
    except OSError as exc:
        problems.append(f"Não consegui ler {label}: {exc}")
    return {}


def _has_vertex_key(dotenv: dict[str, str]) -> bool:
    return bool(
        os.environ.get("VERTEX_API_KEY")
        or os.environ.get("GEMINI_API_KEY")
        or dotenv.get("VERTEX_API_KEY")
        or dotenv.get("GEMINI_API_KEY")
    )


def _local_llm_enabled(settings: dict) -> bool:
    return bool(settings.get("local_llm", {}).get("enabled", True))


def _local_llm_spec(settings: dict) -> ModelSpec:
    cfg = settings.get("local_llm", {})
    file_name = cfg.get("model_file") or DEFAULT_LOCAL_LLM_FILE
    if file_name == DEFAULT_LOCAL_LLM_FILE:
        return LOCAL_LLM_SPEC
    return ModelSpec(
        "local_llm", MODELS_DIR / file_name, cfg.get("model_url") or DEFAULT_LOCAL_LLM_URL
    )


def _local_tool_llm_spec(settings: dict) -> ModelSpec:
    cfg = settings.get("local_llm", {})
    file_name = cfg.get("tool_model_file") or DEFAULT_LOCAL_TOOL_LLM_FILE
    if file_name == DEFAULT_LOCAL_TOOL_LLM_FILE:
        return LOCAL_TOOL_LLM_SPEC
    return ModelSpec(
        "local_tool_llm",
        MODELS_DIR / file_name,
        cfg.get("tool_model_url") or DEFAULT_LOCAL_TOOL_LLM_URL,
    )


def load_config(
    settings_path: Path = SETTINGS_PATH, secrets_path: Path = SECRETS_PATH
) -> tuple[dict, dict, list[str]]:
    """Lê settings.toml, secrets.toml e .env. Retorna (settings, secrets, problemas).

    Arquivo ausente ou inválido vira um problema descrito (e um dict vazio),
    nunca uma exceção: a interface mostra o aviso em vez de fechar. O
    config/secrets.toml é opcional quando a chave do Vertex AI vem do .env ou
    do ambiente.
    """
    dotenv = _load_dotenv(DOTENV_PATH)
    problems: list[str] = []
    settings = _read_toml(settings_path, "config/settings.toml", problems)
    if problems:
        problems[-1] += " Usando os padrões (copie config/settings.example.toml)."
    secrets = _read_toml(
        secrets_path,
        "config/secrets.toml",
        problems,
        required=not _has_vertex_key(dotenv) and not _local_llm_enabled(settings),
    )
    return settings, secrets, problems


class NullTTS:
    """TTS desligado (--no-tts): mesma interface do TTSSpeaker, sem áudio."""

    def speak(self, text: str) -> None:
        pass

    def stop_speaking(self) -> None:
        pass

    def is_busy(self) -> bool:
        return False

    def shutdown(self) -> None:
        pass


def build_tts(settings: dict, tts_backend: str | None, no_tts: bool) -> TTSSpeaker | NullTTS:
    if no_tts:
        logger.info("TTS desativado por --no-tts.")
        return NullTTS()
    tts_cfg = settings.get("tts", {})
    backend = tts_backend or tts_cfg.get("backend", "piper")
    return TTSSpeaker(
        backend=backend,
        # PIPER_BIN/PIPER_MODEL: definidos no Dockerfile; o settings.toml tem prioridade.
        piper_bin=tts_cfg.get("piper_bin") or os.environ.get("PIPER_BIN", "piper"),
        piper_model=tts_cfg.get("piper_model") or os.environ.get("PIPER_MODEL", ""),
        rate=tts_cfg.get("rate", 160),
        lang=tts_cfg.get("lang", "pt-br"),
    )


def build_camera(settings: dict) -> CameraCapture | None:
    cam_cfg = settings.get("camera", {})
    if not cam_cfg.get("enabled", True):
        logger.info("Câmera desativada via config/settings.toml [camera] enabled=false.")
        return None
    return CameraCapture(
        device=cam_cfg.get("device", 0),
        width=cam_cfg.get("width", 1280),
        height=cam_cfg.get("height", 720),
        max_side=cam_cfg.get("max_side", 1024),
        jpeg_quality=cam_cfg.get("jpeg_quality", 85),
        warmup_frames=cam_cfg.get("warmup_frames", 8),
        save_dir=cam_cfg.get("save_dir") or None,
    )


def build_llm(settings: dict, secrets: dict) -> tuple[Any | None, str | None]:
    """Cria o cliente LLM híbrido. Retorna (cliente, None) ou (None, motivo legível)."""
    dotenv = _load_dotenv(DOTENV_PATH)
    api_cfg = settings.get("api", {})
    secret_api = secrets.get("api", {})
    api_key = (
        os.environ.get("VERTEX_API_KEY")
        or dotenv.get("VERTEX_API_KEY")
        or os.environ.get("GEMINI_API_KEY")
        or dotenv.get("GEMINI_API_KEY")
        or secret_api.get("key", "")
    )
    local_cfg = settings.get("local_llm", {})
    local_enabled = _local_llm_enabled(settings)

    local = None
    if local_enabled:
        try:
            from api.local_llm import LocalLLMClient

            spec = _local_llm_spec(settings)
            tool_spec = _local_tool_llm_spec(settings)
            local = LocalLLMClient(
                model_path=spec.path,
                model_url=spec.url,
                tool_model_path=tool_spec.path,
                tool_model_url=tool_spec.url,
                n_ctx=int(local_cfg.get("n_ctx", 4096)),
                n_threads=int(local_cfg.get("n_threads", 4)),
            )
        except Exception as exc:
            logger.warning("Modo offline indisponível: %s", type(exc).__name__)

    cloud = None
    if api_key:
        project = (
            os.environ.get("VERTEX_PROJECT")
            or dotenv.get("VERTEX_PROJECT")
            or api_cfg.get("project")
            or secret_api.get("project")
            or DEFAULT_VERTEX_PROJECT
        )
        location = (
            os.environ.get("VERTEX_LOCATION")
            or dotenv.get("VERTEX_LOCATION")
            or api_cfg.get("location")
            or secret_api.get("location")
            or DEFAULT_VERTEX_LOCATION
        )
        try:
            from api.llm_client import LLMClient

            timeout = float(api_cfg.get("timeout_s", 30.0))
            image_model = api_cfg.get("image_model") or DEFAULT_IMAGE_MODEL
            fast_model = api_cfg.get("fast_model") or DEFAULT_FAST_MODEL
            cloud = LLMClient(
                api_key=api_key,
                model=api_cfg.get("model") or DEFAULT_MODEL,
                timeout=timeout,
                image_model=image_model,
                fast_model=fast_model,
                vertexai=bool(api_cfg.get("vertexai", True)),
                project=project,
                location=location,
            )
        except Exception as exc:
            logger.error("Falha ao criar o cliente LLM: %s", type(exc).__name__)

    if cloud is None and local is None:
        if not api_key:
            motivo = (
                "Chave da API não configurada: defina VERTEX_API_KEY no .env "
                "(veja .env.example) ou [api] key em config/secrets.toml."
            )
            if local_enabled:
                motivo += " O modo offline também não pôde ser iniciado."
            return None, motivo
        return None, "Não consegui iniciar o cliente da IA."
    mode = local_cfg.get("mode", "auto")
    if local is None and mode == "local":
        mode = "auto"
    if cloud is None and mode == "cloud":
        mode = "auto"
    from api.hybrid_llm import HybridLLMClient

    return HybridLLMClient(cloud=cloud, local=local, mode=mode), None


class Services:
    """Serviços compartilhados de uma execução da aplicação.

    Parâmetros
    ----------
    settings, secrets : dict
        Conteúdo de config/settings.toml e config/secrets.toml.
    tts_backend : str | None
        Força um backend de TTS (senão usa [tts] backend).
    no_tts : bool
        Desliga a síntese de voz.
    config_problems : list[str]
        Problemas encontrados por load_config(), exibidos no menu.
    """

    def __init__(
        self,
        settings: dict,
        secrets: dict,
        *,
        tts_backend: str | None = None,
        no_tts: bool = False,
        config_problems: list[str] | None = None,
    ):
        self.settings = settings
        self.config_problems = list(config_problems or [])
        self.llm, self.llm_problem = build_llm(settings, secrets)
        self.tts: Any = build_tts(settings, tts_backend, no_tts)
        self.camera = build_camera(settings)
        # Preferência de interface lida pelos módulos que têm campos de texto.
        self.on_screen_keyboard = bool(settings.get("display", {}).get("on_screen_keyboard", True))
        models_cfg = settings.get("models", {})
        self._auto_download_models = bool(models_cfg.get("auto_download", True))
        self._local_llm_spec = _local_llm_spec(settings)
        self._local_tool_llm_spec = _local_tool_llm_spec(settings)
        self._include_local_llm = _local_llm_enabled(settings) and bool(
            models_cfg.get("download_local_llm", True)
        )
        self._asr: WhisperEngine | None = None
        self._asr_task: asyncio.Task | None = None
        self._preload_task: asyncio.Task | None = None
        self._models_task: asyncio.Task | None = None

    @property
    def voice_output_available(self) -> bool:
        return not isinstance(self.tts, NullTTS)

    @property
    def llm_mode_label(self) -> str:
        return getattr(self.llm, "status_label", "") if self.llm is not None else ""

    def cycle_llm_mode(self) -> str:
        cycle = getattr(self.llm, "cycle_mode", None)
        return cycle() if callable(cycle) else ""

    async def get_asr(self) -> WhisperEngine:
        """WhisperEngine compartilhado, carregado na primeira chamada (em thread).

        Chamadas concorrentes esperam o mesmo carregamento; cancelar quem espera
        não cancela o carregamento. Levanta SpeechUnavailable em caso de falha
        (e a próxima chamada tenta de novo).
        """
        if self._asr is not None:
            return self._asr
        if self._asr_task is None:
            self._asr_task = asyncio.create_task(asyncio.to_thread(self._load_asr), name="asr-load")
        task = self._asr_task
        try:
            self._asr = await asyncio.shield(task)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if self._asr_task is task:
                self._asr_task = None
            logger.error("Falha ao carregar o Whisper: %s", exc)
            raise SpeechUnavailable(
                "O reconhecimento de voz não pôde ser carregado. Na primeira execução o "
                "modelo Whisper é baixado da internet; confira a conexão."
            ) from exc
        return self._asr

    def preload_asr(self) -> None:
        """Começa a carregar o Whisper sem ninguém esperar. Idempotente; falha só
        vai para o log (quem chamar get_asr() depois tenta de novo)."""
        if self._asr is not None or self._asr_task is not None or self._preload_task is not None:
            return

        async def run() -> None:
            try:
                await self.get_asr()
            except SpeechUnavailable:
                pass  # get_asr() já registrou o motivo

        self._preload_task = asyncio.get_running_loop().create_task(run(), name="asr-preload")
        logger.info("Pré-carregando o reconhecimento de voz.")

    def preload_models(self) -> None:
        """Baixa em segundo plano os modelos ONNX que faltam. Idempotente."""
        if not self._auto_download_models or self._models_task is not None:
            return

        self._models_task = asyncio.get_running_loop().create_task(
            asyncio.to_thread(
                ensure_all_models,
                include_local_llm=self._include_local_llm,
                local_llm_spec=self._local_llm_spec,
                local_tool_llm_spec=self._local_tool_llm_spec,
            ),
            name="models-download",
        )
        logger.info("Verificando os modelos locais.")

    def _load_asr(self) -> WhisperEngine:
        from stt.whisper_engine import WhisperEngine

        stt_cfg = self.settings.get("stt", {})
        return WhisperEngine(
            model_size=stt_cfg.get("whisper_model", "small"),
            device=stt_cfg.get("whisper_device", "cpu"),
            compute_type=stt_cfg.get("whisper_compute_type", "int8"),
            language=stt_cfg.get("language", "pt"),
        )

    def make_recorder(self) -> VoiceRecorder:
        """Gravador novo (o microfone é um recurso do módulo, não compartilhado)."""
        from stt.recorder import VoiceRecorder

        return VoiceRecorder()

    def close(self) -> None:
        """Encerra o que tem thread/processo próprio. Idempotente."""
        if self.llm is not None:
            self.llm.cancel_stream()
            close = getattr(self.llm, "close", None)
            if callable(close):
                close()
        self.tts.stop_speaking()
        self.tts.shutdown()
        for task in (self._preload_task, self._asr_task, self._models_task):
            if task is not None and not task.done():
                task.cancel()
