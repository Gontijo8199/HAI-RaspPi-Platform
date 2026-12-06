"""Tela Você contra a IA: missões, consultas rápidas e comparativo final."""

from qthelpers import click, find, label, pump, until

from modules.contra_agente import VsAgentModule


async def test_pagina_carrega_e_compara_aluno_com_o_agente(make_app):
    app = make_app(modules=lambda s: [VsAgentModule(s)])
    await app.enter_module(app.modules[0])
    await pump(0.5)
    window = app.window

    for name in (
        "backButton",
        "challenge0",
        "challenge1",
        "challenge2",
        "challengeTitle",
        "challengePrompt",
        "toolBuscarPistas",
        "toolConsultarMapa",
        "toolVerificarHorario",
        "toolCalcular",
        "toolArgumentField",
        "callToolButton",
        "userSteps",
        "finalAnswerField",
        "submitButton",
        "status",
    ):
        assert find(window, name) is not None, name

    for name in (
        "challenge0",
        "toolBuscarPistas",
        "toolCalcular",
        "callToolButton",
        "submitButton",
    ):
        item = find(window, name)
        bottom = item.mapToScene(item.boundingRect().bottomRight())
        assert item.height() >= 48, name
        assert bottom.y() <= window.height() and bottom.x() <= window.width(), name

    click(window, find(window, "challenge1"))
    await pump(0.05)
    assert app.page.challengeIndex == 1
    assert "Museu" in label(find(window, "challengePrompt"))

    click(window, find(window, "quickQuery0"))
    await pump(0.05)
    assert app.page.userSteps.count == 2
    assert app.page.userToolCount == 1
    assert label(find(window, "toolArgumentField")) == app.page.quickQueries[0]

    find(window, "finalAnswerField").setProperty("text", "Sala 3 e 25 minutos")
    click(window, find(window, "submitButton"))
    await until(lambda: app.page.phase == "compare")
    await pump(0.1)

    assert find(window, "comparisonSummary") is not None
    assert find(window, "userBadge") is not None
    assert find(window, "agentBadge") is not None
    assert label(find(window, "userStepCount")) == "Passos usados: 1"
    assert label(find(window, "agentStepCount")) == "Passos usados: 0"
    assert label(find(window, "userAnswer")) == "Sala 3 e 25 minutos"
    assert label(find(window, "agentAnswer")) == "Resposta final."

    click(window, find(window, "retryButton"))
    await pump(0.05)
    assert app.page.phase == "play"
    assert app.page.challengeIndex == 2
    assert app.page.userSteps.count == 0
