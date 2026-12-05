import pytest
from qthelpers import click, find, pump, until

from modules.proxima_palavra import NextWordModule


async def test_pagina_carrega_e_os_fluxos_basicos_funcionam(make_app):
    app = make_app(modules=lambda s: [NextWordModule(s)])
    await app.enter_module(app.modules[0])
    await pump(0.5)
    window = app.window

    for name in (
        "backButton",
        "modeQuizButton",
        "modeExploreButton",
        "promptField",
        "micButton",
        "predictButton",
        "resetButton",
        "status",
    ):
        assert find(window, name) is not None, name
    assert find(window, "scoreText") is None
    for i in range(4):
        assert find(window, "preset" + str(i)) is not None

    click(window, find(window, "preset0"))
    await pump(0.05)
    assert app.page.text == "Era uma vez um robô que"

    click(window, find(window, "predictButton"))
    await until(lambda: find(window, "option0") is not None)
    await pump(0.1)
    assert find(window, "option0").height() >= 48

    click(window, find(window, "option0"))
    await pump(0.1)
    assert app.page.revealed is True
    assert find(window, "scoreText") is not None
    assert find(window, "continueButton") is not None

    click(window, find(window, "continueButton"))
    await until(lambda: app.page.busy is False)
    await pump(0.1)
    assert app.page.text.startswith("Era uma vez um robô que ")

    click(window, find(window, "modeExploreButton"))
    await pump(0.1)
    for name in ("tempConservador", "tempNormal", "tempCriativo"):
        assert find(window, name) is not None
    click(window, find(window, "tempConservador"))
    await pump(0.05)
    assert app.page.temperature == pytest.approx(0.3)
