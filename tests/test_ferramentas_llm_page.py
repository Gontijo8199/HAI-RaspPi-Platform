"""Tela do laboratório IA com Ferramentas: missões, chips e resultado limpo."""

from qthelpers import click, find, label, pump, until

from modules.ferramentas_llm import ToolsLabModule


async def test_pagina_carrega_e_mostra_missao_ferramentas_e_resposta(make_app):
    app = make_app(modules=lambda s: [ToolsLabModule(s)])
    await app.enter_module(app.modules[0])
    await pump(0.5)
    window = app.window

    for name in (
        "backButton",
        "missionButton1",
        "missionButton2",
        "missionButton3",
        "toolDocs",
        "toolCalc",
        "toolAgenda",
        "missionTitle",
        "missionQuestion",
        "askButton",
        "answer",
        "status",
    ):
        assert find(window, name) is not None, name

    for name in ("missionButton1", "toolDocs", "toolCalc", "toolAgenda", "askButton"):
        item = find(window, name)
        bottom = item.mapToScene(item.boundingRect().bottomRight())
        assert item.height() >= 48, name
        assert bottom.y() <= window.height() and bottom.x() <= window.width(), name

    docs = find(window, "toolDocs")
    assert label(docs) == "📄 Documentos"
    click(window, docs)
    await pump(0.05)
    assert app.page.toolDocs is True
    assert label(find(window, "toolDocs")).startswith("✓")
    assert find(window, "stepsEmpty") is not None

    click(window, find(window, "missionButton2"))
    await pump(0.05)
    assert app.page.missionIndex == 1
    assert "Combo Espacial" in label(find(window, "missionQuestion"))

    click(window, find(window, "askButton"))
    await until(lambda: app.page.hasResult)
    await pump(0.1)
    assert label(find(window, "answer")) == "Resposta final."
    assert find(window, "verdict") is not None
    assert find(window, "lesson") is not None

    click(window, find(window, "toolDocs"))
    await pump(0.05)
    assert app.page.toolDocs is False
    assert label(find(window, "toolDocs")) == "📄 Documentos"
