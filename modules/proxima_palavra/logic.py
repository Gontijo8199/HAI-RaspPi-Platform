"""
Regras da atividade "Próxima Palavra", sem Qt.

A temperatura reaplica o softmax sobre as probabilidades já recebidas: ajustar
o controle não faz uma nova chamada à API.
"""

from __future__ import annotations

import math
import random

PRESET_PROMPTS = [
    "Era uma vez um robô que",
    "O céu fica azul porque",
    "Na aula de ciências nós",
    "Um bom amigo sempre",
]

_PUNCTUATION = ",.;:!?…"
_MIN_TEMPERATURE = 0.1
_MAX_TEMPERATURE = 2.5
_EPSILON = 1e-12


def apply_temperature(
    candidates: list[tuple[str, float]], temperature: float
) -> list[tuple[str, float]]:
    """Recalcula as probabilidades como no Transformer Explainer."""
    if not candidates:
        return []
    temp = max(_MIN_TEMPERATURE, min(_MAX_TEMPERATURE, temperature))
    logits = [math.log(max(prob, _EPSILON)) / temp for _token, prob in candidates]
    peak = max(logits)
    weights = [math.exp(logit - peak) for logit in logits]
    total = sum(weights)
    return [(token, weight / total) for (token, _prob), weight in zip(candidates, weights)]


def append_token(text: str, token: str) -> str:
    """Junta a palavra ao texto, sem espaço antes de pontuação."""
    token = token.strip()
    if not token:
        return text
    text = text.rstrip()
    if not text:
        return token
    if token[0] in _PUNCTUATION:
        return text + token
    return f"{text} {token}"


def evaluate_guess(candidates: list[tuple[str, float]], chosen_token: str) -> dict:
    """Compara a escolha do aluno com a palavra mais provável da IA."""
    if not candidates:
        return {
            "top_token": "",
            "correct": False,
            "message": "Ainda não há palavras para avaliar.",
        }
    top_token, top_prob = max(candidates, key=lambda item: item[1])
    correct = chosen_token.strip() == top_token
    percent = round(top_prob * 100)
    if correct:
        message = f'Você acertou! A IA escolheu "{top_token}" ({percent}%).'
    else:
        message = f'A IA escolheu "{top_token}" ({percent}%), não "{chosen_token.strip()}".'
    return {"top_token": top_token, "correct": correct, "message": message}


def shuffle_for_quiz(candidates: list[tuple[str, float]], seed: int) -> list[tuple[str, float]]:
    """Embaralha de forma determinística para o aluno não deduzir pela ordem."""
    shuffled = list(candidates)
    random.Random(seed).shuffle(shuffled)
    return shuffled
