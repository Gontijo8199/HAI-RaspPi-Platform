import pytest
from qthelpers import click, find, label, pump, until

from modules.proxima_palavra import NextWordModule


async def test_pagina_carrega_e_os_fluxos_basicos_funcionam(make_app):
    app = make_app(modules=lambda s: [NextWordModule(s)])
    await app.enter_module(app.modules[0])
    await pump(0.5)
    window = app.window

    for name in (
        "backButton",
        "promptField",
        "micButton",
        "predictButton",
        "resetButton",
        "instruction",
        "status",
        "modeGuess",
        "modeExplore",
    ):
        assert find(window, name) is not None, name

    for name in ("backButton", "micButton", "predictButton", "resetButton"):
        item = find(window, name)
        bottom = item.mapToScene(item.boundingRect().bottomRight())
        assert item.height() >= 48, name
        assert bottom.y() <= window.height() and bottom.x() <= window.width(), name
    assert app.page.scoreText == "Acertos: 0 · Erros: 0 · Sequência: 0"
    assert find(window, "scoreText") is not None
    for i in range(3):
        assert find(window, "preset" + str(i)) is not None, i

    click(window, find(window, "preset0"))
    await pump(0.05)
    assert app.page.text == "Era uma vez um robô que"
    assert find(window, "preset0") is None

    click(window, find(window, "predictButton"))
    await until(lambda: find(window, "option0") is not None)
    await pump(0.1)
    card = find(window, "option0")
    assert card.height() >= 48
    assert card.mapToScene(card.boundingRect().bottomRight()).y() <= window.height()
    assert card.mapToScene(card.boundingRect().bottomRight()).x() <= window.width()

    click(window, find(window, "option0"))
    await pump(0.1)
    assert app.page.revealed is True
    assert app.page.text == "Era uma vez um robô que"
    assert app.page.rounds == 1
    assert label(find(window, "feedback")) != ""
    assert find(window, "scoreText") is not None
    next_word = find(window, "nextWordButton")
    assert next_word is not None
    assert next_word.height() >= 48
    assert next_word.mapToScene(next_word.boundingRect().bottomRight()).y() <= window.height()

    click(window, next_word)
    await until(lambda: app.page.text != "Era uma vez um robô que")
    await pump(0.1)
    assert app.page.text.startswith("Era uma vez um robô que ")
    assert app.page.revealed is False

    click(window, find(window, "modeExplore"))
    await pump(0.05)
    assert app.page.mode == "explore"
    assert find(window, "scoreText") is None
    click(window, find(window, "modeGuess"))
    await pump(0.05)
    assert app.page.mode == "quiz"
    assert find(window, "scoreText") is not None

    for name in ("creativityCalma", "creativityNormal", "creativityCriativa"):
        assert find(window, name) is not None, name
    click(window, find(window, "creativityCalma"))
    await pump(0.05)
    assert app.page.temperature == pytest.approx(0.3)
    click(window, find(window, "creativityCriativa"))
    await pump(0.05)
    assert app.page.temperature == pytest.approx(1.6)

    click(window, find(window, "resetButton"))
    await pump(0.05)
    assert app.page.text == ""
    assert app.page.scoreText == "Acertos: 0 · Erros: 0 · Sequência: 0"
    assert find(window, "scoreText") is not None
