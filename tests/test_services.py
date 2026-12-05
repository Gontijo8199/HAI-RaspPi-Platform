"""Configuração e serviços compartilhados (core/services.py)."""

import asyncio
from unittest.mock import MagicMock, patch

import pytest

from core.services import (
    DEFAULT_VERTEX_LOCATION,
    DEFAULT_VERTEX_PROJECT,
    NullTTS,
    Services,
    SpeechUnavailable,
    _load_dotenv,
    build_llm,
    load_config,
)


def _sem_ambiente_vertex(monkeypatch, tmp_path):
    monkeypatch.setattr("core.services.DOTENV_PATH", tmp_path / ".env")
    for name in ("VERTEX_API_KEY", "GEMINI_API_KEY", "VERTEX_PROJECT", "VERTEX_LOCATION"):
        monkeypatch.delenv(name, raising=False)


def test_load_dotenv_le_chaves_e_remove_aspas(tmp_path):
    path = tmp_path / ".env"
    path.write_text(
        "VERTEX_API_KEY=\"chave\"\n# comentário\n\nVERTEX_PROJECT='projeto'\nSEM_VALOR\n"
    )
    assert _load_dotenv(path) == {"VERTEX_API_KEY": "chave", "VERTEX_PROJECT": "projeto"}
    assert _load_dotenv(tmp_path / "nao-existe") == {}


def test_load_config_sem_arquivos_nao_quebra(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    settings, secrets, problems = load_config(tmp_path / "a.toml", tmp_path / "b.toml")
    assert settings == {} and secrets == {}
    assert len(problems) == 1
    assert "settings.example.toml" in problems[0]


def test_load_config_com_modo_local_desligado_exige_secrets(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    (tmp_path / "s.toml").write_text("[local_llm]\nenabled = false\n")
    _settings, _secrets, problems = load_config(tmp_path / "s.toml", tmp_path / "k.toml")
    assert len(problems) == 1
    assert "secrets.toml" in problems[0]


def test_load_config_nao_exige_secrets_com_chave_no_dotenv(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    (tmp_path / ".env").write_text("VERTEX_API_KEY=chave\n")
    settings, secrets, problems = load_config(tmp_path / "s.toml", tmp_path / "secrets.toml")
    assert settings == {} and secrets == {}
    assert len(problems) == 1
    assert "settings.example.toml" in problems[0]


def test_load_config_nao_exige_secrets_com_chave_no_ambiente(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "chave")
    _settings, _secrets, problems = load_config(tmp_path / "s.toml", tmp_path / "secrets.toml")
    assert len(problems) == 1
    assert "secrets.toml" not in problems[0]


def test_load_config_toml_invalido_vira_problema(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    (tmp_path / "s.toml").write_text("[api\nmodel=")
    (tmp_path / "k.toml").write_text('[api]\nkey = "x"\n')
    _settings, secrets, problems = load_config(tmp_path / "s.toml", tmp_path / "k.toml")
    assert secrets == {"api": {"key": "x"}}
    assert "formatação" in problems[0]


def test_build_llm_sem_chave_explica_o_problema(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    client, problem = build_llm({"local_llm": {"enabled": False}}, {})
    assert client is None
    assert "VERTEX_API_KEY" in problem and "secrets.toml" in problem


def test_build_llm_sem_chave_abre_o_modo_local(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    client, problem = build_llm({}, {})
    assert problem is None
    assert client is not None and client.is_local
    assert client.status_label == "Auto · Local"


@patch("google.genai.Client")
def test_build_llm_usa_o_modelo_configurado(mock_genai, tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    client, problem = build_llm(
        {"api": {"model": "modelo-x"}, "local_llm": {"enabled": False}},
        {"api": {"key": "k"}},
    )
    assert problem is None and client._cloud.model == "modelo-x"
    kwargs = mock_genai.call_args.kwargs
    assert kwargs["vertexai"] is True
    assert kwargs["project"] == DEFAULT_VERTEX_PROJECT
    assert kwargs["location"] == DEFAULT_VERTEX_LOCATION


@patch("google.genai.Client")
def test_build_llm_le_vertex_do_ambiente(mock_genai, tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    monkeypatch.setenv("VERTEX_API_KEY", "chave")
    monkeypatch.setenv("VERTEX_PROJECT", "projeto")
    monkeypatch.setenv("VERTEX_LOCATION", "regiao")
    client, problem = build_llm({"local_llm": {"enabled": False}}, {})
    assert problem is None
    assert client._cloud.model == "gemini-2.5-flash"
    assert client._cloud.fast_model == "gemini-2.5-flash-lite"
    kwargs = mock_genai.call_args.kwargs
    assert kwargs["api_key"] == "chave"
    assert kwargs["project"] == "projeto"
    assert kwargs["location"] == "regiao"


@patch("google.genai.Client")
def test_build_llm_le_vertex_do_dotenv(mock_genai, tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    (tmp_path / ".env").write_text(
        "VERTEX_API_KEY=chave\nVERTEX_PROJECT=projeto\nVERTEX_LOCATION=regiao\n"
    )
    _client, problem = build_llm(
        {"api": {"project": "do-settings"}, "local_llm": {"enabled": False}}, {}
    )
    assert problem is None
    kwargs = mock_genai.call_args.kwargs
    assert kwargs["api_key"] == "chave"
    assert kwargs["project"] == "projeto"
    assert kwargs["location"] == "regiao"


@patch("google.genai.Client")
def test_build_llm_pode_desligar_vertex(mock_genai, tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    client, problem = build_llm(
        {"api": {"vertexai": False}, "local_llm": {"enabled": False}}, {"api": {"key": "k"}}
    )
    assert problem is None and client._cloud.model == "gemini-2.5-flash"
    mock_genai.assert_called_once_with(api_key="k")


def _services(**kw):
    with patch("core.services.build_llm", return_value=(None, "sem chave")):
        return Services({"camera": {"enabled": False}}, {}, no_tts=True, **kw)


def test_services_sem_chave_e_sem_tts(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    services = _services(config_problems=["faltou algo"])
    assert services.llm is None and services.llm_problem
    assert isinstance(services.tts, NullTTS)
    assert services.voice_output_available is False
    assert services.camera is None
    services.close()


def test_modo_da_ia_abre_sem_chave_e_cicla_entre_local_e_auto(tmp_path, monkeypatch):
    _sem_ambiente_vertex(monkeypatch, tmp_path)
    services = Services({"camera": {"enabled": False}}, {}, no_tts=True)
    assert services.llm is not None and services.llm_problem is None
    assert services.llm_mode_label == "Auto · Local"
    assert services.cycle_llm_mode() == "local"
    assert services.llm_mode_label == "Local (Offline)"
    assert services.cycle_llm_mode() == "auto"
    services.close()


async def test_whisper_e_carregado_uma_vez_e_compartilhado():
    services = _services()
    engine = MagicMock()
    with patch.object(Services, "_load_asr", return_value=engine) as load:
        a, b = await asyncio.gather(services.get_asr(), services.get_asr())
        c = await services.get_asr()
    assert a is b is c is engine
    load.assert_called_once()


async def test_falha_do_whisper_e_legivel_e_permite_tentar_de_novo():
    services = _services()
    with patch.object(Services, "_load_asr", side_effect=[OSError("sem rede"), "ok"]):
        with pytest.raises(SpeechUnavailable):
            await services.get_asr()
        assert await services.get_asr() == "ok"


async def test_cancelar_quem_espera_nao_cancela_o_carregamento():
    services = _services()
    import threading

    liberar = threading.Event()

    def lento():
        liberar.wait(2)
        return "engine"

    with patch.object(Services, "_load_asr", side_effect=lento):
        espera = asyncio.create_task(services.get_asr())
        await asyncio.sleep(0.01)
        espera.cancel()
        with pytest.raises(asyncio.CancelledError):
            await espera
        liberar.set()
        assert await services.get_asr() == "engine"


def test_teclado_na_tela_vem_ligado_por_padrao_e_pode_ser_desligado():
    assert _services().on_screen_keyboard is True
    with patch("core.services.build_llm", return_value=(None, "sem chave")):
        services = Services(
            {"camera": {"enabled": False}, "display": {"on_screen_keyboard": False}},
            {},
            no_tts=True,
        )
    assert services.on_screen_keyboard is False


def test_caminhos_do_piper_vem_do_ambiente_quando_o_settings_nao_define(monkeypatch):
    from core.services import build_tts

    monkeypatch.setenv("PIPER_BIN", "/opt/piper/piper/piper")
    monkeypatch.setenv("PIPER_MODEL", "/opt/piper/voices/voz.onnx")
    with patch("core.services.TTSSpeaker") as speaker:
        build_tts({"tts": {"backend": "piper"}}, None, False)
        build_tts({"tts": {"piper_bin": "/meu/piper"}}, None, False)
    first, second = speaker.call_args_list
    assert first.kwargs["piper_bin"] == "/opt/piper/piper/piper"
    assert first.kwargs["piper_model"] == "/opt/piper/voices/voz.onnx"
    assert second.kwargs["piper_bin"] == "/meu/piper"  # settings.toml tem prioridade


async def test_preload_carrega_uma_vez_em_segundo_plano():
    services = _services()
    engine = MagicMock()
    with patch.object(Services, "_load_asr", return_value=engine) as load:
        services.preload_asr()
        services.preload_asr()  # idempotente
        assert await services.get_asr() is engine  # quem chega depois reaproveita
    load.assert_called_once()


async def test_falha_no_preload_nao_vaza_excecao_e_permite_tentar_de_novo():
    services = _services()
    with patch.object(Services, "_load_asr", side_effect=[OSError("sem rede"), "ok"]):
        services.preload_asr()
        await asyncio.sleep(0.05)
        assert services._preload_task.done() and services._preload_task.exception() is None
        assert await services.get_asr() == "ok"
