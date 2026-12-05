"""Ditado por voz reutilizável (stt/dictation.py) com microfone simulado."""

import asyncio

from fakes import FakeServices

from stt.dictation import VoiceDictation
from stt.recorder import MicrophoneError


def _spawner():
    tasks = []

    def spawn(coro):
        tasks.append(asyncio.create_task(coro))

    return spawn, tasks


async def test_grava_para_e_entrega_o_texto_transcrito():
    services = FakeServices()
    textos, estados = [], []
    spawn, tasks = _spawner()
    dictation = VoiceDictation(services, spawn, textos.append, lambda *args: estados.append(args))

    dictation.open()
    recorder = services.recorders[0]
    assert recorder.opened == 1

    dictation.toggle()
    assert recorder.recording
    assert estados[-1] == (True, False, "Gravando… toque para parar.")

    dictation.toggle()
    assert estados[-1] == (False, True, "Transcrevendo…")
    await asyncio.gather(*tasks)

    assert textos == ["quanto é dois mais dois"]
    assert services.asr.calls == 1
    assert estados[-1] == (False, False, "")

    await dictation.close()
    assert recorder.closed == 1


async def test_silencio_nao_chama_o_whisper():
    services = FakeServices()
    textos, estados = [], []
    spawn, tasks = _spawner()
    dictation = VoiceDictation(services, spawn, textos.append, lambda *args: estados.append(args))
    dictation.open()
    services.recorders[0].audio = b"\x00\x00" * 16000

    dictation.toggle()
    dictation.toggle()
    await asyncio.gather(*tasks)

    assert textos == []
    assert services.asr.calls == 0
    assert "Não ouvi nada" in estados[-1][2]


async def test_microfone_indisponivel_marca_o_motivo():
    services = FakeServices()

    def sem_microfone():
        raise MicrophoneError("Não consegui abrir o microfone.")

    services.make_recorder = sem_microfone
    estados = []
    spawn, _tasks = _spawner()
    dictation = VoiceDictation(
        services, spawn, lambda _text: None, lambda *args: estados.append(args)
    )

    dictation.open()
    dictation.toggle()

    assert dictation.available is False
    assert "microfone" in dictation.reason
    assert estados == [(False, False, "Não consegui abrir o microfone.")]


async def test_resultado_atrasado_apos_close_e_descartado():
    services = FakeServices()
    textos = []
    spawn, tasks = _spawner()
    dictation = VoiceDictation(services, spawn, textos.append, lambda *_args: None)
    dictation.open()
    services.asr.gate = asyncio.Event()

    dictation.toggle()
    dictation.toggle()
    await asyncio.sleep(0)
    await dictation.close()

    services.asr.gate.set()
    await asyncio.gather(*tasks)

    assert textos == []


async def test_close_cancela_gravacao_e_e_idempotente():
    services = FakeServices()
    spawn, _tasks = _spawner()
    dictation = VoiceDictation(services, spawn, lambda _text: None, lambda *_args: None)
    dictation.open()
    recorder = services.recorders[0]
    dictation.toggle()
    assert recorder.recording

    await dictation.close()
    await dictation.close()

    assert recorder.recording is False
    assert recorder.closed == 1
