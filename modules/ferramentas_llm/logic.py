"""
Regra do laboratório "IA com Ferramentas": base fictícia da Escola Horizonte
Azul, calculadora segura e verificação das respostas.

Sem Qt: os testes exercitam tudo direto (tests/test_ferramentas_llm_logic.py).
"""

from __future__ import annotations

import ast
import math
import re
import unicodedata
from dataclasses import dataclass


class CalculationError(ValueError):
    """Expressão recusada pela calculadora. A mensagem é legível para o aluno."""


@dataclass(frozen=True)
class Mission:
    id: str
    title: str
    question: str
    required_tools: list[str]
    expected_terms: list[str]
    answer_hint: str


DOCUMENTS: dict[str, str] = {
    "feira_ciencias": (
        "Regulamento da Feira de Ciências — Escola Horizonte Azul\n"
        "Tema: Planetas e Robôs\n"
        "Local: Sala 204\n"
        "Data: sábado, às 9h\n"
        "Os grupos apresentam maquetes de planetas e robôs feitos na Oficina de Robótica."
    ),
    "cantina": (
        "Cardápio da cantina — Escola Horizonte Azul\n"
        "Combo Espacial: sanduíche, suco e sobremesa por R$ 13,50.\n"
        "Combo Terrestre: lanche natural e água por R$ 10,00.\n"
        "Suco natural: R$ 4,00."
    ),
    "robotica": (
        "Regulamento da Oficina de Robótica — Escola Horizonte Azul\n"
        "Encontros: quinta-feira, às 15h, no Laboratório 2.\n"
        "Capacidade: 24 vagas.\n"
        "As inscrições ficam abertas até terça-feira, na secretaria."
    ),
}

AGENDA: tuple[dict[str, str], ...] = (
    {
        "evento": "Oficina de Robótica",
        "dia": "quinta-feira",
        "hora": "15h",
        "local": "Laboratório 2",
    },
    {
        "evento": "Palestra de Astronomia",
        "dia": "terça-feira",
        "hora": "10h",
        "local": "Auditório",
    },
    {
        "evento": "Feira de Ciências",
        "dia": "sábado",
        "hora": "9h",
        "local": "Sala 204",
    },
)

TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "buscar_documentos",
        "description": (
            "Busca documentos internos da Escola Horizonte Azul com temas, regulamentos, "
            "cardápio com preços da cantina e capacidade de vagas das oficinas."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "termo": {
                    "type": "string",
                    "description": "Assunto a procurar, como feira, cantina ou robótica.",
                }
            },
            "required": ["termo"],
        },
    },
    {
        "name": "calcular",
        "description": "Calcula uma expressão aritmética com +, -, *, / e parênteses.",
        "parameters": {
            "type": "object",
            "properties": {
                "expressao": {
                    "type": "string",
                    "description": "Expressão aritmética, como 14 * 13.5.",
                }
            },
            "required": ["expressao"],
        },
    },
    {
        "name": "consultar_agenda",
        "description": (
            "Consulta a agenda da Escola Horizonte Azul (apenas dia, hora e local dos eventos; "
            "não contém temas, preços nem número de vagas)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "evento": {
                    "type": "string",
                    "description": "Nome ou assunto do evento, como oficina ou astronomia.",
                }
            },
            "required": ["evento"],
        },
    },
]

MISSIONS: list[Mission] = [
    Mission(
        id="documentos",
        title="Missão 1",
        question="Qual é o tema da Feira de Ciências da Escola Horizonte Azul e em que sala acontece?",
        required_tools=["buscar_documentos"],
        expected_terms=["Planetas e Robôs", "204"],
        answer_hint="Ligue a Busca em Documentos para achar o regulamento da feira.",
    ),
    Mission(
        id="documentos_calculadora",
        title="Missão 2",
        question=(
            "Se 14 alunos comprarem o Combo Espacial na cantina da Escola Horizonte Azul, "
            "qual será o valor total?"
        ),
        required_tools=["buscar_documentos", "calcular"],
        expected_terms=["189"],
        answer_hint="Ligue a Busca em Documentos e a Calculadora.",
    ),
    Mission(
        id="documentos_agenda_calculadora",
        title="Missão 3",
        question=(
            "Em que dia da semana acontece a Oficina de Robótica da Escola Horizonte Azul "
            "e quantas vagas sobram se já há 11 inscritos?"
        ),
        required_tools=["buscar_documentos", "consultar_agenda", "calcular"],
        expected_terms=["quinta", "13"],
        answer_hint="Ligue as três ferramentas: documentos, agenda e calculadora.",
    ),
]

_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div)
_MAX_EXPRESSION_LENGTH = 200
_TOOL_LABELS = {
    "buscar_documentos": "Busca em Documentos",
    "calcular": "Calculadora",
    "consultar_agenda": "Agenda da Escola",
}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", str(text))
    return decomposed.encode("ascii", "ignore").decode().lower().strip()


def _matches(term: str, text: str) -> bool:
    if not term:
        return False
    if term in text:
        return True
    return all(part in text for part in term.split())


def safe_calculate(expression: str) -> str:
    text = str(expression).strip()
    if len(text) > _MAX_EXPRESSION_LENGTH:
        raise CalculationError("A expressão é longa demais.")
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    try:
        tree = ast.parse(text, mode="eval")
        value = _eval_node(tree.body)
        if not math.isfinite(float(value)):
            raise CalculationError("O resultado não é um número válido.")
    except CalculationError:
        raise
    except ZeroDivisionError as exc:
        raise CalculationError("Não dá para dividir por zero.") from exc
    except (OverflowError, RecursionError, ValueError, SyntaxError, MemoryError, TypeError) as exc:
        raise CalculationError("A expressão não é uma conta válida.") from exc
    return _format_number(value)


def _eval_node(node: ast.AST) -> int | float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        if isinstance(node.value, bool):
            raise CalculationError("Use apenas números e contas simples.")
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _eval_node(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp) and isinstance(node.op, _ALLOWED_BINOPS):
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        return left / right
    raise CalculationError("A calculadora aceita apenas +, -, *, /, parênteses e números.")


def _format_number(value: int | float) -> str:
    if isinstance(value, int):
        return str(value)
    rounded = round(value, 10)
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.10f}".rstrip("0").rstrip(".")


def buscar_documentos(termo: str) -> str:
    term = _normalize(termo)
    if not term:
        return "Informe uma palavra para buscar nos documentos da escola."
    found = [content for content in DOCUMENTS.values() if _matches(term, _normalize(content))]
    if not found:
        return f'Nenhum documento encontrado para "{termo}".'
    return "\n\n".join(found)


def consultar_agenda(evento: str) -> str:
    term = _normalize(evento)
    if not term:
        return "\n".join(_format_event(item) for item in AGENDA)
    found = [item for item in AGENDA if _matches(term, _normalize(item["evento"]))]
    if not found:
        return f'Nenhum evento encontrado na agenda para "{evento}".'
    return "\n".join(_format_event(item) for item in found)


def _format_event(item: dict[str, str]) -> str:
    return f"{item['evento']}: {item['dia']}, às {item['hora']} ({item['local']})."


def execute_tool(name: str, args: dict[str, object]) -> str:
    values = args or {}
    if name == "buscar_documentos":
        return buscar_documentos(str(values.get("termo", "")))
    if name == "consultar_agenda":
        return consultar_agenda(str(values.get("evento", "")))
    if name == "calcular":
        expression = values.get("expressao", values.get("expression", ""))
        try:
            return safe_calculate(str(expression))
        except CalculationError as exc:
            return f"Erro no cálculo: {exc}"
    return f"Ferramenta desconhecida: {name}"


def selected_declarations(docs: bool, calc: bool, agenda: bool) -> list[dict]:
    enabled = {
        "buscar_documentos": docs,
        "calcular": calc,
        "consultar_agenda": agenda,
    }
    return [item for item in TOOL_DEFINITIONS if enabled[item["name"]]]


def _term_present(term: str, text: str) -> bool:
    if term.isdigit():
        pattern = re.compile(rf"(?<!\d){re.escape(term)}(?!\d)")
        for match in pattern.finditer(text):
            tail = text[match.end() : match.end() + 4]
            if tail.startswith(("h", ":")):
                continue
            decimal = re.match(r"[.,](\d+)", tail)
            if decimal and decimal.group(1).strip("0"):
                continue
            return True
        return False
    return re.search(rf"(?<!\w){re.escape(term)}s?(?!\w)", text) is not None


def evaluate_answer(mission: Mission, answer: str, tools_used: list[str]) -> dict:
    text = answer.strip()
    normalized = _normalize(text)
    correct = bool(text) and all(
        _term_present(_normalize(term), normalized) for term in mission.expected_terms
    )
    missing = [name for name in mission.required_tools if name not in tools_used]
    missing_text = ", ".join(_TOOL_LABELS.get(name, name) for name in missing)
    if not text:
        verdict = "⚠ Resposta incorreta — tente ligar as ferramentas certas!"
        lesson = "A IA não devolveu uma resposta."
        if missing:
            lesson += f" Faltaram as ferramentas: {missing_text}."
    elif correct:
        verdict = "✓ Resposta correta!"
        if missing:
            lesson = (
                "A IA chutou sem consultar as ferramentas: faltaram "
                f"{missing_text}. A resposta acertou por sorte."
            )
        elif tools_used:
            lesson = (
                f"A IA usou {len(tools_used)} ferramenta(s) e encontrou os dados na base local. "
                "Sem as ferramentas certas, o modelo teria que inventar a resposta."
            )
        else:
            lesson = (
                "A resposta certa não veio de uma consulta à base local. "
                "Confira se as ferramentas necessárias foram usadas."
            )
    else:
        verdict = "⚠ Resposta incorreta — tente ligar as ferramentas certas!"
        if missing:
            lesson = (
                f"A IA chutou sem consultar as ferramentas: faltaram {missing_text}. "
                "Por isso ela alucinou: inventou dados que não estão no treino dela."
            )
        else:
            lesson = (
                "As ferramentas certas estavam ligadas, mas a resposta não trouxe os dados "
                "esperados. Peça de novo para a IA consultar a base da escola."
            )
    return {"correct": correct, "verdict": verdict, "lesson": lesson}
