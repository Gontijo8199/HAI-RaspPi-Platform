"""Tela do módulo Ler escrita manual: cartão de previsão, botão Limpar e grade."""

import asyncio

import numpy as np
from qthelpers import click, items, pump

from modules.escrita_manual.classifier import DigitModelError
from modules.escrita_manual.logic import CANVAS_SIZE, GRID_SIZE
from modules.escrita_manual.module import HandwritingModule


class FakeClassifier:
    def __init__(self, digit=7, error=None):
        self.digit = digit
        self.error = error

    def predict(self, grid):
        if self.error is not None:
            raise self.error
        probs = np.full(10, 0.01, dtype=np.float32)
        probs[self.digit] = 0.91
        return probs / probs.sum()


def item(window, name):
    return next(i for i in items(window) if i.objectName() == name)


async def open_page(make_app, classifier):
    app = make_app(modules=lambda services: [HandwritingModule(services)])
    gate = asyncio.Event()

    async def get_classifier():
        await gate.wait()
        return classifier

    app.modules[0]._get_classifier = get_classifier
    assert await app.enter_module(app.modules[0])
    await pump(0.2)
    return app, gate


async def test_cartao_mostra_carregamento_previsao_e_nova_tinta(make_app):
    app, gate = await open_page(make_app, FakeClassifier())
    page = app.page
    window = app.window
    hint = item(window, "predictionHint")

    assert hint.property("text") == "Desenhe um número de 0 a 9"
    assert not item(window, "clearButton").property("enabled")
    assert not item(window, "predictedConfidence").isVisible()

    page.drawStroke(0.5, 0.2, 0.5, 0.8)
    await pump(0.05)
    assert hint.property("text") == "Solte o dedo para reconhecer."
    assert item(window, "clearButton").property("enabled")
    assert not item(window, "predictedConfidence").isVisible()

    page.finishStroke()
    await pump(0.05)
    assert hint.property("text") == "Olhando o desenho…"
    assert not item(window, "predictedConfidence").isVisible()

    gate.set()
    await pump(0.2)
    assert item(window, "predictedDigit").property("text") == "7"
    assert item(window, "predictedConfidence").property("text") == "91%"
    assert item(window, "predictedConfidence").isVisible()
    assert not hint.isVisible()

    page.drawStroke(0.2, 0.5, 0.8, 0.5)
    await pump(0.05)
    assert hint.isVisible()
    assert hint.property("text") == "Solte o dedo para reconhecer."
    assert not item(window, "predictedConfidence").isVisible()


async def test_cartao_mostra_erro_do_modelo(make_app):
    error = DigitModelError("O modelo de escrita manual não foi baixado.")
    app, gate = await open_page(make_app, FakeClassifier(error=error))
    page = app.page
    window = app.window
    page.drawStroke(0.5, 0.2, 0.5, 0.8)
    page.finishStroke()
    gate.set()
    await pump(0.2)

    hint = item(window, "predictionHint")
    assert hint.isVisible()
    assert hint.property("text") == str(error)
    assert not item(window, "predictedConfidence").isVisible()


async def test_botao_ver_grade_alterna_para_a_versao_28x28(make_app):
    app, _ = await open_page(make_app, FakeClassifier())
    page = app.page
    window = app.window
    canvas = item(window, "drawCanvas")

    page.drawStroke(0.5, 0.2, 0.5, 0.8)
    assert len(page.pixels) == CANVAS_SIZE * CANVAS_SIZE
    assert len(page.gridPixels) == GRID_SIZE * GRID_SIZE
    assert max(page.gridPixels) > 0.0
    assert not canvas.property("gridOn")

    click(window, item(window, "gridToggleButton"))
    await pump(0.05)
    assert page.showGrid
    assert canvas.property("gridOn")

    click(window, item(window, "gridToggleButton"))
    await pump(0.05)
    assert not page.showGrid
    assert not canvas.property("gridOn")
