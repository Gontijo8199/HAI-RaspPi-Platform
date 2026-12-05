"""Roteamento online/offline, cache de conectividade e fallback para o modelo local."""

import threading

import pytest
from fakes import FakeLLM

from api.connectivity import ConnectivityMonitor, has_internet
from api.hybrid_llm import HybridLLMClient
from api.llm_client import LLMError

_REDE = "Sem conexão com o serviço de IA. Verifique a internet e tente de novo."


def _monitor(online):
    monitor = ConnectivityMonitor(ttl_s=60, probe=lambda: online)
    if not online:
        monitor.mark_offline()
    return monitor


def test_has_internet_fecha_a_conexao(monkeypatch):
    fechadas = []

    class Conexao:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            fechadas.append(True)

    monkeypatch.setattr("api.connectivity.socket.create_connection", lambda *_a, **_k: Conexao())
    assert has_internet() is True
    assert fechadas == [True]


def test_has_internet_falha_sem_rede(monkeypatch):
    def falha(*_args, **_kwargs):
        raise OSError("sem rede")

    monkeypatch.setattr("api.connectivity.socket.create_connection", falha)
    assert has_internet() is False


def test_monitor_cacheia_o_probe():
    chamadas = []

    def probe():
        chamadas.append(1)
        return True

    monitor = ConnectivityMonitor(ttl_s=60, probe=probe)
    assert monitor.is_online() is True
    assert monitor.is_online() is True
    assert len(chamadas) == 1
    assert monitor.is_online(force=True) is True
    assert len(chamadas) == 2


def test_monitor_reprova_depois_do_ttl():
    valores = iter([True, False])
    monitor = ConnectivityMonitor(ttl_s=0, probe=lambda: next(valores))
    assert monitor.is_online() is True
    assert monitor.is_online() is False


def test_marcar_offline_e_online_atualiza_o_cache():
    monitor = ConnectivityMonitor(ttl_s=60, probe=lambda: True)
    monitor.mark_offline()
    assert monitor.cached_online() is False
    assert monitor.is_online() is False
    monitor.mark_online()
    assert monitor.cached_online() is True
    assert monitor.is_online() is True


def test_cached_online_comeca_em_true_sem_abrir_socket():
    chamadas = []
    monitor = ConnectivityMonitor(ttl_s=60, probe=lambda: chamadas.append(1) or True)
    assert monitor.cached_online() is True
    assert chamadas == []


async def test_check_online_roda_em_thread():
    threads = []

    def probe():
        threads.append(threading.current_thread())
        return True

    monitor = ConnectivityMonitor(ttl_s=0, probe=probe)
    assert await monitor.check_online() is True
    assert threads[0] is not threading.main_thread()


def test_status_label_nao_chama_o_probe_sincrono():
    chamadas = []
    monitor = ConnectivityMonitor(ttl_s=60, probe=lambda: chamadas.append(1) or True)
    hybrid = HybridLLMClient(cloud=FakeLLM(), local=FakeLLM(), connectivity=monitor)

    assert hybrid.status_label == "Auto · Nuvem"
    assert hybrid.active_backend == "cloud"
    assert chamadas == []


async def test_auto_online_usa_a_nuvem():
    cloud = FakeLLM(tokens=["nuvem"])
    local = FakeLLM(tokens=["local"])
    hybrid = HybridLLMClient(cloud=cloud, local=local, connectivity=_monitor(True))

    assert hybrid.active_backend == "cloud"
    assert hybrid.status_label == "Auto · Nuvem"
    assert [token async for token in hybrid.send_parts_stream(["oi"])] == ["nuvem"]


async def test_auto_offline_usa_o_modelo_local():
    cloud = FakeLLM(tokens=["nuvem"])
    local = FakeLLM(tokens=["local"])
    hybrid = HybridLLMClient(cloud=cloud, local=local, connectivity=_monitor(False))

    assert hybrid.active_backend == "local"
    assert hybrid.is_local is True
    assert hybrid.status_label == "Auto · Local"
    assert [token async for token in hybrid.send_parts_stream(["oi"])] == ["local"]


async def test_fallback_automatico_quando_a_nuvem_falha_por_rede():
    mudancas = []
    cloud = FakeLLM(tokens=(), error=LLMError(_REDE))
    local = FakeLLM(tokens=["local"])
    monitor = _monitor(True)
    hybrid = HybridLLMClient(
        cloud=cloud,
        local=local,
        connectivity=monitor,
        on_backend_changed=lambda: mudancas.append(1),
    )

    assert hybrid.active_backend == "cloud"
    tokens = [token async for token in hybrid.send_parts_stream(["oi"])]

    assert tokens == ["local"]
    assert monitor.is_online() is False
    assert mudancas == [1]
    assert hybrid.active_backend == "local"


async def test_fallback_nao_acontece_em_modo_cloud_explicito():
    cloud = FakeLLM(tokens=(), error=LLMError(_REDE))
    local = FakeLLM(tokens=["local"])
    hybrid = HybridLLMClient(cloud=cloud, local=local, mode="cloud", connectivity=_monitor(True))

    with pytest.raises(LLMError):
        async for _token in hybrid.send_parts_stream(["oi"]):
            pass


async def test_erro_de_rede_apos_token_marca_offline():
    cloud = FakeLLM(tokens=["parcial"], error=LLMError(_REDE))
    local = FakeLLM(tokens=["local"])
    monitor = _monitor(True)
    hybrid = HybridLLMClient(cloud=cloud, local=local, connectivity=monitor)
    recebidos = []

    with pytest.raises(LLMError):
        async for token in hybrid.send_parts_stream(["oi"]):
            recebidos.append(token)

    assert recebidos == ["parcial"]
    assert monitor.cached_online() is False


async def test_mudanca_de_conectividade_notifica_ao_escolher_backend():
    online = True
    monitor = ConnectivityMonitor(ttl_s=0, probe=lambda: online)
    avisos = []
    cloud = FakeLLM(tokens=["nuvem"])
    local = FakeLLM(tokens=["local"])
    hybrid = HybridLLMClient(
        cloud=cloud,
        local=local,
        connectivity=monitor,
        on_backend_changed=lambda: avisos.append(1),
    )

    online = False
    tokens = [token async for token in hybrid.send_parts_stream(["oi"])]

    assert tokens == ["local"]
    assert avisos == [1]
    assert hybrid.status_label == "Auto · Local"


def test_ciclo_de_modos_e_rotulos():
    hybrid = HybridLLMClient(cloud=FakeLLM(), local=FakeLLM(), connectivity=_monitor(True))

    assert hybrid.mode == "auto"
    assert hybrid.cycle_mode() == "local"
    assert hybrid.status_label == "Local (Offline)"
    assert hybrid.cycle_mode() == "cloud"
    assert hybrid.status_label == "Nuvem (Wi-Fi)"
    assert hybrid.cycle_mode() == "auto"
    assert hybrid.status_label == "Auto · Nuvem"

    with pytest.raises(ValueError):
        hybrid.set_mode("invalido")


def test_ciclo_pula_backend_indisponivel():
    local = FakeLLM()
    sem_nuvem = HybridLLMClient(cloud=None, local=local)
    assert sem_nuvem.active_backend == "local"
    assert sem_nuvem.cycle_mode() == "local"
    assert sem_nuvem.cycle_mode() == "auto"

    cloud = FakeLLM()
    sem_local = HybridLLMClient(cloud=cloud, local=None, connectivity=_monitor(True))
    assert sem_local.active_backend == "cloud"
    assert sem_local.cycle_mode() == "cloud"
    assert sem_local.cycle_mode() == "auto"


async def test_generate_image_offline_recusa_com_mensagem_clara():
    hybrid = HybridLLMClient(cloud=FakeLLM(), local=FakeLLM(), mode="local")

    with pytest.raises(LLMError, match="Wi-Fi"):
        await hybrid.generate_image("um gato")

    somente_local = HybridLLMClient(cloud=None, local=FakeLLM())
    with pytest.raises(LLMError, match="Wi-Fi"):
        await somente_local.generate_image("um gato")


async def test_generate_image_online_delega_para_a_nuvem():
    cloud = FakeLLM()
    hybrid = HybridLLMClient(cloud=cloud, local=FakeLLM(), connectivity=_monitor(True))

    assert await hybrid.generate_image("um gato")
    assert cloud.image_prompts == ["um gato"]


async def test_generate_image_com_falha_de_rede_marca_offline():
    cloud = FakeLLM(error=LLMError(_REDE))
    monitor = _monitor(True)
    hybrid = HybridLLMClient(cloud=cloud, local=FakeLLM(), connectivity=monitor)

    with pytest.raises(LLMError):
        await hybrid.generate_image("um gato")
    assert monitor.is_online() is False


async def test_next_token_probs_tambem_faz_fallback():
    cloud = FakeLLM(error=LLMError(_REDE))
    local = FakeLLM(token_probs=[("local", 0.9)])
    hybrid = HybridLLMClient(cloud=cloud, local=local, connectivity=_monitor(True))

    assert await hybrid.next_token_probs("texto") == [("local", 0.9)]


async def test_generate_with_tools_tambem_faz_fallback():
    cloud = FakeLLM(error=LLMError(_REDE))
    local = FakeLLM(tools_result=("pronto", [{"type": "tool_call"}]))
    hybrid = HybridLLMClient(cloud=cloud, local=local, connectivity=_monitor(True))

    assert await hybrid.generate_with_tools("oi", [], lambda _name, _args: "") == (
        "pronto",
        [{"type": "tool_call"}],
    )


def test_cancelar_e_resetar_repassam_para_os_dois_backends():
    cloud = FakeLLM()
    local = FakeLLM()
    hybrid = HybridLLMClient(cloud=cloud, local=local)

    hybrid.cancel_stream()
    hybrid.resetar_sessao()

    assert cloud.cancels == local.cancels == 1
    assert cloud.resets == local.resets == 1
