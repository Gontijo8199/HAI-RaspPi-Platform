"""Download automático dos modelos ONNX (vision/model_downloader.py e Services)."""

import asyncio
import io
from unittest.mock import patch

import pytest

import vision.model_downloader as downloader
from core.services import Services
from vision.model_downloader import (
    DEFAULT_LOCAL_LLM_FILE,
    ModelDownloadError,
    ModelSpec,
    ensure_all_models,
    ensure_model,
)


def _services(**settings) -> Services:
    with patch("core.services.build_llm", return_value=(None, "sem chave")):
        return Services({"camera": {"enabled": False}, **settings}, {}, no_tts=True)


def test_modelo_existente_nao_acessa_a_rede(tmp_path, monkeypatch):
    target = tmp_path / "m.onnx"
    target.write_bytes(b"onnx")

    def fail(*args, **kwargs):
        raise AssertionError("não deveria acessar a rede")

    monkeypatch.setattr(downloader.urllib.request, "urlopen", fail)
    assert ensure_model(target, "http://exemplo/m.onnx") == target


def test_baixa_para_part_e_troca_no_final(tmp_path, monkeypatch):
    target = tmp_path / "sub" / "m.onnx"
    partial = target.with_suffix(".part")
    visto = {}

    def fake_urlopen(url, *, timeout, context):
        visto["final"] = target.exists()
        visto["part"] = partial.exists()
        return io.BytesIO(b"onnx")

    monkeypatch.setattr(downloader.urllib.request, "urlopen", fake_urlopen)
    assert ensure_model(target, "http://exemplo/m.onnx") == target
    assert target.read_bytes() == b"onnx"
    assert not partial.exists()
    assert visto == {"final": False, "part": False}


def test_falha_de_rede_remove_part_e_levanta_erro(tmp_path, monkeypatch):
    target = tmp_path / "m.onnx"
    partial = target.with_suffix(".part")
    partial.write_bytes(b"lixo")

    def fail(*args, **kwargs):
        raise OSError("sem rede")

    monkeypatch.setattr(downloader.urllib.request, "urlopen", fail)
    with pytest.raises(ModelDownloadError):
        ensure_model(target, "http://exemplo/m.onnx")
    assert not partial.exists() and not target.exists()


def test_download_truncado_nao_vira_modelo(tmp_path, monkeypatch):
    target = tmp_path / "m.onnx"

    class Curta(io.BytesIO):
        headers = {"Content-Length": "100"}

    def fake_urlopen(url, *, timeout, context):
        return Curta(b"x" * 40)

    monkeypatch.setattr(downloader.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(ModelDownloadError):
        ensure_model(target, "http://exemplo/m.onnx")
    assert not target.exists() and not target.with_suffix(".part").exists()


def test_ensure_all_continua_quando_um_modelo_falha(tmp_path, monkeypatch):
    specs = (
        ModelSpec("ok", tmp_path / "ok.onnx", "http://exemplo/ok.onnx"),
        ModelSpec("ruim", tmp_path / "ruim.onnx", "http://exemplo/ruim.onnx"),
    )

    def fake_urlopen(url, *, timeout, context):
        if url.endswith("ruim.onnx"):
            raise OSError("sem rede")
        return io.BytesIO(b"onnx")

    monkeypatch.setattr(downloader.urllib.request, "urlopen", fake_urlopen)
    assert ensure_all_models(specs, include_local_llm=False) == {"ok": True, "ruim": False}


def test_ensure_all_tambem_baixa_o_llm_local(tmp_path, monkeypatch):
    specs = (ModelSpec("ok", tmp_path / "ok.onnx", "http://exemplo/ok.onnx"),)
    local = ModelSpec("local", tmp_path / "local.gguf", "http://exemplo/local.gguf")
    tool = ModelSpec("tools", tmp_path / "tools.gguf", "http://exemplo/tools.gguf")

    def fake_urlopen(url, *, timeout, context):
        return io.BytesIO(b"gguf")

    monkeypatch.setattr(downloader.urllib.request, "urlopen", fake_urlopen)
    assert ensure_all_models(specs, local_llm_spec=local, local_tool_llm_spec=tool) == {
        "ok": True,
        "local": True,
        "tools": True,
    }
    assert local.path.read_bytes() == b"gguf"


async def test_preload_models_baixa_em_segundo_plano():
    services = _services()
    with patch("core.services.ensure_all_models", return_value={}) as download:
        services.preload_models()
        services.preload_models()
        await asyncio.wait_for(services._models_task, timeout=1)
    download.assert_called_once()


async def test_preload_models_respeita_auto_download_false():
    services = _services(models={"auto_download": False})
    with patch("core.services.ensure_all_models") as download:
        services.preload_models()
    assert services._models_task is None
    download.assert_not_called()


async def test_preload_models_inclui_o_llm_local_por_padrao():
    services = _services()
    with patch("core.services.ensure_all_models", return_value={}) as download:
        services.preload_models()
        await asyncio.wait_for(services._models_task, timeout=1)
    kwargs = download.call_args.kwargs
    assert kwargs["include_local_llm"] is True
    assert kwargs["local_llm_spec"].path.name == DEFAULT_LOCAL_LLM_FILE


async def test_preload_models_pode_pular_o_llm_local():
    services = _services(models={"download_local_llm": False})
    with patch("core.services.ensure_all_models", return_value={}) as download:
        services.preload_models()
        await asyncio.wait_for(services._models_task, timeout=1)
    assert download.call_args.kwargs["include_local_llm"] is False
