"""Controller do módulo Ler escrita manual com um classificador de mentira."""

import asyncio

import numpy as np

from modules.escrita_manual.classifier import DigitModelError
from modules.escrita_manual.controller import HandwritingController
from modules.escrita_manual.logic import CANVAS_SIZE, GRID_SIZE


class FakeClassifier:
    def __init__(self, digit=7, error=None):
        self.digit = digit
        self.error = error
        self.calls = 0
        self.shapes = []

    def predict(self, grid):
        self.calls += 1
        self.shapes.append(grid.shape)
        if self.error is not None:
            raise self.error
        probs = np.full(10, 0.01, dtype=np.float32)
        probs[self.digit] = 0.91
        return probs / probs.sum()


def make(classifier=None, gate=None):
    tasks = []
    classifier = classifier or FakeClassifier()

    async def get_classifier():
        if gate is not None:
            await gate.wait()
        return classifier

    def spawn(coro):
        tasks.append(asyncio.get_running_loop().create_task(coro))

    controller = HandwritingController("Ler escrita manual", lambda: None, get_classifier, spawn)
    return controller, tasks


async def run(tasks):
    await asyncio.gather(*tasks)
    tasks.clear()


async def test_desenhar_e_prever():
    classifier = FakeClassifier(digit=7)
    controller, tasks = make(classifier)

    assert not controller.hasInk
    assert controller.predictedDigit == ""
    assert len(controller.pixels) == CANVAS_SIZE * CANVAS_SIZE
    assert len(controller.gridPixels) == GRID_SIZE * GRID_SIZE
    assert len(controller.probabilities.rows) == 10

    controller.drawStroke(0.5, 0.2, 0.5, 0.8)
    assert controller.hasInk
    assert max(controller.pixels) > 0.0
    assert max(controller.gridPixels) > 0.0

    controller.finishStroke()
    assert controller.status == "Olhando o desenho…"
    await run(tasks)

    assert classifier.calls == 1
    assert classifier.shapes == [(CANVAS_SIZE, CANVAS_SIZE)]
    assert controller.predictedDigit == "7"
    assert np.isclose(controller.predictedConfidence, 0.91)
    assert not controller.error
    assert [row["digit"] for row in controller.probabilities.rows if row["winner"]] == ["7"]
    assert np.isclose(sum(row["confidence"] for row in controller.probabilities.rows), 1.0)
    controller.close()


async def test_novo_traco_apaga_previsao_antiga():
    classifier = FakeClassifier(digit=7)
    controller, tasks = make(classifier)
    controller.drawStroke(0.5, 0.2, 0.5, 0.8)
    controller.finishStroke()
    await run(tasks)
    assert controller.predictedDigit == "7"

    controller.drawStroke(0.2, 0.5, 0.8, 0.5)

    assert controller.predictedDigit == ""
    assert controller.predictedConfidence == 0.0
    assert controller.status == ""
    assert not controller.error
    assert all(row["confidence"] == 0.0 for row in controller.probabilities.rows)
    assert not any(row["winner"] for row in controller.probabilities.rows)
    controller.close()


async def test_limpar_volta_ao_estado_inicial():
    controller, tasks = make()
    controller.toggleGrid()
    controller.drawStroke(0.3, 0.3, 0.7, 0.7)
    controller.finishStroke()
    await run(tasks)

    controller.clear()

    assert not controller.hasInk
    assert controller.showGrid
    assert controller.predictedDigit == ""
    assert controller.predictedConfidence == 0.0
    assert max(controller.pixels) == 0.0
    assert max(controller.gridPixels) == 0.0
    assert not controller.error
    assert controller.status == ""
    assert all(row["confidence"] == 0.0 for row in controller.probabilities.rows)
    assert not any(row["winner"] for row in controller.probabilities.rows)
    controller.close()


async def test_alternar_grade():
    controller, _ = make()

    assert not controller.showGrid
    controller.toggleGrid()
    assert controller.showGrid
    controller.toggleGrid()
    assert not controller.showGrid
    controller.close()


async def test_nao_preve_sem_tinta():
    controller, tasks = make()

    controller.finishStroke()

    assert tasks == []
    assert controller.predictedDigit == ""
    controller.close()


class RowClassifier:
    def predict(self, grid):
        row = int(0.8 * (grid.shape[0] - 1))
        digit = 7 if grid[row].sum() > 0.0 else 1
        probs = np.full(10, 0.01, dtype=np.float32)
        probs[digit] = 0.91
        return probs / probs.sum()


async def test_previsao_atrasada_e_ignorada_se_o_desenho_mudou():
    gate = asyncio.Event()
    controller, tasks = make(RowClassifier(), gate)

    controller.drawStroke(0.2, 0.2, 0.8, 0.2)
    controller.finishStroke()
    controller.drawStroke(0.2, 0.8, 0.8, 0.8)
    controller.finishStroke()
    gate.set()
    await run(tasks)

    assert controller.predictedDigit == "7"
    controller.close()


async def test_limpar_ignora_previsao_que_ainda_vai_chegar():
    gate = asyncio.Event()
    controller, tasks = make(gate=gate)

    controller.drawStroke(0.5, 0.2, 0.5, 0.8)
    controller.finishStroke()
    controller.clear()
    gate.set()
    await run(tasks)

    assert controller.predictedDigit == ""
    assert max(controller.pixels) == 0.0
    controller.close()


async def test_erro_do_modelo_vira_aviso():
    error = DigitModelError("O modelo de escrita manual não foi baixado.")
    controller, tasks = make(FakeClassifier(error=error))

    controller.drawStroke(0.5, 0.2, 0.5, 0.8)
    controller.finishStroke()
    await run(tasks)

    assert controller.error
    assert "não foi baixado" in controller.status
    assert controller.predictedDigit == ""
    controller.close()


async def test_erro_inesperado_vira_aviso(caplog):
    controller, tasks = make(FakeClassifier(error=ValueError("dado secreto")))

    controller.drawStroke(0.5, 0.2, 0.5, 0.8)
    controller.finishStroke()
    await run(tasks)

    assert controller.error
    assert "Não consegui reconhecer" in controller.status
    assert "ValueError" in caplog.text
    assert "dado secreto" not in caplog.text

    controller.drawStroke(0.2, 0.5, 0.8, 0.5)
    assert not controller.error
    assert controller.status == ""
    controller.close()


async def test_depois_de_fechar_ignora_tudo():
    controller, tasks = make()
    controller.drawStroke(0.5, 0.2, 0.5, 0.8)
    controller.finishStroke()
    controller.close()

    await run(tasks)
    controller.drawStroke(0.1, 0.1, 0.9, 0.9)
    controller.finishStroke()
    controller.clear()
    controller.toggleGrid()

    assert controller.predictedDigit == ""
    assert not controller.showGrid
    assert tasks == []
