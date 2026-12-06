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
    ):
        assert find(window, name) is not None, name

    for name in ("backButton", "micButton", "predictButton", "resetButton"):
        item = find(window, name)
        bottom = item.mapToScene(item.boundingRect().bottomRight())
        assert item.height() >= 48, name
        assert bottom.y() <= window.height() and bottom.x() <= window.width(), name
    assert find(window, "scoreText") is None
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
    await until(lambda: app.page.busy is False)
    await pump(0.1)
    assert app.page.text.startswith("Era uma vez um robô que ")
    assert app.page.text != "Era uma vez um robô que"
    assert app.page.rounds == 1
    assert label(find(window, "feedback")) != ""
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
    assert find(window, "scoreText") is None
