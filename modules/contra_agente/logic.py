"""
Missões, ferramentas e correção do módulo "Você contra a IA".

Sem Qt: o aluno e o Agente de IA usam exatamente a mesma base de pistas e as
mesmas quatro ferramentas. A resposta é conferida por termos esperados, sem
depender de uma frase exata.
"""

from __future__ import annotations

import ast
import math
import operator
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Challenge:
    title: str
    prompt: str
    expected_terms: list[str]
    quick_queries: dict[str, list[str]]


CHALLENGES: list[Challenge] = [
    Challenge(
        title="O Mistério do Robô Perdido",
        prompt=(
            "Descubra em qual sala está o Robô Z-9 e quantos minutos faltam para a "
            "bateria acabar se ele está ligado há 35 minutos."
        ),
        expected_terms=["sala 3", "25"],
        quick_queries={
            "buscar_pistas": ["Z-9", "robô Z-9"],
            "consultar_mapa": ["Sala 3"],
            "verificar_horario": ["bateria"],
            "calcular": ["60 - 35"],
        },
    ),
    Challenge(
        title="Planejando o Passeio",
        prompt=(
            "Qual ônibus leva ao Museu da Ciência saindo às 14h e quanto custará a "
            "passagem de ida e volta para 6 alunos?"
        ),
        expected_terms=["42", "54"],
        quick_queries={
            "buscar_pistas": ["Museu da Ciência"],
            "consultar_mapa": ["Museu da Ciência"],
            "verificar_horario": ["ônibus"],
            "calcular": ["4.50 * 2 * 6"],
        },
    ),
    Challenge(
        title="O Experimento da Estufa",
        prompt=(
            "Qual planta precisa de menos água na Estufa B e quantos litros serão "
            "usados nela durante 7 dias?"
        ),
        expected_terms=["cacto", "0.7|700 ml"],
        quick_queries={
            "buscar_pistas": ["Estufa B"],
            "consultar_mapa": ["Estufa B"],
            "verificar_horario": ["irrigação"],
            "calcular": ["0,1 * 7"],
        },
    ),
]

AGENT_TOOL_DECLARATIONS: list[dict[str, object]] = [
    {
        "name": "buscar_pistas",
        "description": "Busca pistas nas fichas e relatórios locais da escola.",
        "parameters": {
            "type": "object",
            "properties": {
                "consulta": {"type": "string", "description": "Palavra ou nome procurado."}
            },
            "required": ["consulta"],
        },
    },
    {
        "name": "consultar_mapa",
        "description": "Consulta salas, rotas e locais da escola.",
        "parameters": {
            "type": "object",
            "properties": {"local": {"type": "string", "description": "Nome do local."}},
            "required": ["local"],
        },
    },
    {
        "name": "verificar_horario",
        "description": "Consulta horários, durações e preços.",
        "parameters": {
            "type": "object",
            "properties": {
                "assunto": {"type": "string", "description": "Horário ou serviço a consultar."}
            },
            "required": ["assunto"],
        },
    },
    {
        "name": "calcular",
        "description": "Calculadora segura com números e as operações + - * / ( ).",
        "parameters": {
            "type": "object",
            "properties": {
                "expressao": {"type": "string", "description": "Conta a ser calculada."}
            },
            "required": ["expressao"],
        },
    },
]

_PISTAS = [
    (
        ("z-9", "robô", "robo"),
        "Ficha do Robô Z-9: foi visto na Sala 3. A bateria carregada dura 60 minutos.",
    ),
    (
        ("museu", "passeio", "ônibus", "onibus"),
        "Relatório de passeio: o Museu da Ciência fica na Avenida Central. A escola fica a "
        "20 minutos dele.",
    ),
    (
        ("estufa", "samambaia", "cacto", "plantas", "água", "agua"),
        "Relatório da Estufa B: a samambaia precisa de 1 litro de água por dia; o cacto "
        "precisa de 0,1 litro por dia.",
    ),
]

_MAPA = [
    (
        ("sala 3", "sala", "robótica", "robotica"),
        "Sala 3: Ala Norte, ao lado do laboratório de robótica. O Robô Z-9 foi visto aqui.",
    ),
    (
        ("museu", "ciência", "ciencia", "avenida"),
        "Museu da Ciência: Avenida Central, 500. O ponto de ônibus fica em frente.",
    ),
    (
        ("estufa", "jardim"),
        "Estufa B: no jardim, atrás do bloco de ciências. Lá ficam a samambaia e o cacto.",
    ),
]

_HORARIOS = [
    (
        ("bateria", "robô", "robo", "z-9"),
        "Bateria do Robô Z-9: dura 60 minutos quando o robô está ligado.",
    ),
    (
        ("ônibus", "onibus", "42", "museu", "passagem"),
        "Ônibus 42: sai do portão da escola às 14h e chega ao Museu da Ciência em 20 "
        "minutos. Passagem: R$ 4,50 por trecho.",
    ),
    (
        ("irrigação", "irrigacao", "estufa", "regar", "dias"),
        "Irrigação da Estufa B: as plantas são regadas uma vez por dia, durante 7 dias.",
    ),
]

_SEARCHES = {"buscar_pistas": _PISTAS, "consultar_mapa": _MAPA, "verificar_horario": _HORARIOS}

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}


class _Unsupported(Exception):
    pass


def safe_calculate(expression: str) -> str:
    expression = expression.strip().replace("×", "*").replace("÷", "/").replace(",", ".")
    if not expression or len(expression) > 100:
        return "Erro: escreva uma conta curta, como 60 - 35."
    try:
        value = _evaluate(ast.parse(expression, mode="eval").body)
        if isinstance(value, complex) or not math.isfinite(value):
            raise _Unsupported
    except (
        SyntaxError,
        _Unsupported,
        TypeError,
        ValueError,
        ZeroDivisionError,
        OverflowError,
        RecursionError,
    ):
        return "Erro: use apenas números e as operações + - * / ( )."
    return _format_number(value)


def run_challenge_tool(name: str, args: dict[str, object]) -> str:
    value = str(next(iter(args.values()), "")).strip()
    if name == "calcular":
        return safe_calculate(value)
    entries = _SEARCHES.get(name)
    if entries is None:
        return f"Ferramenta desconhecida: {name}."
    return _search(entries, value)


def check_solution(challenge: Challenge, answer: str) -> bool:
    text = _normalize(answer)
    if not text:
        return False
    for term in challenge.expected_terms:
        patterns = [_term_pattern(option) for option in term.split("|")]
        if not any(re.search(pattern, text) for pattern in patterns):
            return False
    return True


def format_step_list(steps: list[dict[str, object]]) -> list[dict[str, str]]:
    rows = []
    for step in steps:
        if step.get("type") == "tool_call":
            args = step.get("args") or {}
            shown = ", ".join(_show_arg(value) for value in args.values())
            rows.append({"kind": "call", "line": f"🔧 {step.get('name')}({shown})"})
        else:
            rows.append({"kind": "result", "line": f"→ {step.get('result', '')}"})
    return rows


def _evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 12:
            raise _Unsupported
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    raise _Unsupported


def _format_number(value: float) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return f"{value:.6g}" if isinstance(value, float) else str(value)


def _show_arg(value: object) -> str:
    return f'"{value}"' if isinstance(value, str) else str(value)


def _term_pattern(term: str) -> str:
    term = _normalize(term)
    body = r"\s+".join(re.escape(piece).replace(r"\.", "[.,]") for piece in term.split())
    prefix = r"(?<!\w)" if term[:1].isalpha() else r"(?<!\d)"
    suffix = r"(?!\w)" if term[-1:].isalpha() else r"(?!\d)"
    return prefix + body + suffix


def _search(entries: list[tuple[tuple[str, ...], str]], query: str) -> str:
    text = _normalize(query)
    if not text:
        return "Escreva o que você quer consultar."
    for keywords, answer in entries:
        if any(_normalize(keyword) in text for keyword in keywords):
            return answer
    return f'Nada encontrado para "{query.strip()}". Tente outra palavra.'


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    plain = plain.lower().replace(",", ".")
    kept = "".join(char if char.isalnum() or char in ".," else " " for char in plain)
    return " ".join(kept.split())
