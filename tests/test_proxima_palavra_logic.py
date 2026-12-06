"""Regras da Próxima Palavra (temperatura, junção de tokens e avaliação)."""

import pytest

from modules.proxima_palavra.logic import (
    CONTINUATION_MARK,
    PRESET_PROMPTS,
    append_token,
    append_word,
    apply_temperature,
    evaluate_guess,
    plain_token,
    shuffle_for_quiz,
)

CANDIDATES = [("sempre", 0.7), ("nunca", 0.2), ("juntos", 0.1)]


def test_presets_tem_quatro_frases():
    assert len(PRESET_PROMPTS) == 4
    assert all(prompt and prompt[0].isupper() for prompt in PRESET_PROMPTS)


def test_temperatura_baixa_concentra_no_topo():
    baseline = dict(apply_temperature(CANDIDATES, 1.0))
    low = dict(apply_temperature(CANDIDATES, 0.3))
    assert low["sempre"] > baseline["sempre"]
    assert low["nunca"] < baseline["nunca"]


def test_temperatura_alta_achata_a_distribuicao():
    baseline = dict(apply_temperature(CANDIDATES, 1.0))
    high = dict(apply_temperature(CANDIDATES, 1.8))
    assert high["sempre"] < baseline["sempre"]
    assert high["nunca"] > baseline["nunca"]


def test_temperatura_e_limitada_e_sempre_normalizada():
    for value in (0.0, 0.1, 1.0, 2.5, 99.0):
        result = apply_temperature(CANDIDATES, value)
        assert sum(prob for _token, prob in result) == pytest.approx(1.0)
        assert [token for token, _prob in result] == [token for token, _prob in CANDIDATES]
    assert apply_temperature(CANDIDATES, 0.0) == apply_temperature(CANDIDATES, 0.1)
    assert apply_temperature(CANDIDATES, 99.0) == apply_temperature(CANDIDATES, 2.5)
    assert apply_temperature([], 1.0) == []


def test_append_token_palavras_e_pontuacao():
    assert append_token("Era uma vez", "um") == "Era uma vez um"
    assert append_token("Era uma vez um", ",") == "Era uma vez um,"
    assert append_token("Acabou", ".") == "Acabou."
    assert append_token("Sério", "?") == "Sério?"
    assert append_token("", "Oi") == "Oi"
    assert append_token("Oi ", "mundo") == "Oi mundo"
    assert append_token("Olá", "  mundo  ") == "Olá mundo"
    assert append_token("Olá", "   ") == "Olá"


def test_append_word_junta_continuacoes_sem_espaco():
    assert append_word("Era uma vez um robô que atra", CONTINUATION_MARK + "vessa") == (
        "Era uma vez um robô que atravessa"
    )
    assert append_word("Ele fez a po", CONTINUATION_MARK + "ção") == "Ele fez a poção"
    assert append_word("Ele", CONTINUATION_MARK + "s") == "Eles"
    assert append_word("Ele", "s", continuation=True) == "Eles"
    assert append_word("Ele", "s") == "Ele s"
    assert plain_token(CONTINUATION_MARK + "ção") == "ção"


def test_evaluate_guess_acerto_e_erro():
    right = evaluate_guess(CANDIDATES, "sempre")
    assert right["correct"] is True
    assert right["top_token"] == "sempre"
    assert "acertou" in right["message"].lower()
    assert "sempre" in right["message"]

    wrong = evaluate_guess(CANDIDATES, "nunca")
    assert wrong["correct"] is False
    assert wrong["top_token"] == "sempre"
    assert "escolheu" in wrong["message"].lower()
    assert "sempre" in wrong["message"]

    empty = evaluate_guess([], "qualquer")
    assert empty["correct"] is False and empty["message"]


def test_shuffle_for_quiz_e_deterministico_e_preserva_os_itens():
    first = shuffle_for_quiz(CANDIDATES, seed=7)
    second = shuffle_for_quiz(CANDIDATES, seed=7)
    assert first == second
    assert sorted(first) == sorted(CANDIDATES)
    assert CANDIDATES[0][0] == "sempre"
