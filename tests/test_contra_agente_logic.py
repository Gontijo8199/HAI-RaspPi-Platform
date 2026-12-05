"""Missões e ferramentas do módulo "Você contra a IA" (sem Qt)."""

import pytest

from modules.contra_agente.logic import (
    AGENT_TOOL_DECLARATIONS,
    CHALLENGES,
    check_solution,
    format_step_list,
    run_challenge_tool,
    safe_calculate,
)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2 + 3", "5"),
        ("60 - 35", "25"),
        ("4.50 * 2 * 6", "54"),
        ("0,1 * 7", "0.7"),
        ("10 / 4", "2.5"),
        ("7 // 2", "3"),
        ("7 % 4", "3"),
        ("2 ** 5", "32"),
        ("-3 + 1", "-2"),
        ("(2 + 3) * 4", "20"),
        ("1 / 3", "0.333333"),
        ("13,5 * 2", "27"),
        ("2 × 3", "6"),
        ("8 ÷ 2", "4"),
    ],
)
def test_calculadora_correta(expression, expected):
    assert safe_calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "   ",
        "1 +",
        "a + b",
        "__import__('os')",
        "os.system('rm -rf /')",
        "9 ** 99",
        "1e999",
        "(-1) ** 0.5",
        "(" * 60 + "1" + ")" * 60,
    ],
)
def test_calculadora_recusa_codigo_e_contas_invalidas(expression):
    assert safe_calculate(expression).startswith("Erro")


@pytest.mark.parametrize(
    ("index", "tool", "query", "fragment"),
    [
        (0, "buscar_pistas", "Z-9", "Sala 3"),
        (0, "consultar_mapa", "Sala 3", "Sala 3"),
        (0, "verificar_horario", "bateria", "60 minutos"),
        (0, "calcular", "60 - 35", "25"),
        (1, "buscar_pistas", "Museu da Ciência", "Museu da Ciência"),
        (1, "consultar_mapa", "Museu da Ciência", "Avenida Central"),
        (1, "verificar_horario", "ônibus", "4,50"),
        (1, "calcular", "4.50 * 2 * 6", "54"),
        (2, "buscar_pistas", "Estufa B", "cacto"),
        (2, "consultar_mapa", "Estufa B", "samambaia"),
        (2, "verificar_horario", "irrigação", "7 dias"),
        (2, "calcular", "0,1 * 7", "0.7"),
    ],
)
def test_as_quatro_ferramentas_resolvem_as_tres_missoes(index, tool, query, fragment):
    assert query in CHALLENGES[index].quick_queries[tool]
    assert fragment in run_challenge_tool(tool, {"arg": query})


def test_ferramenta_desconhecida_e_sem_resultado():
    assert run_challenge_tool("abrir_porta", {"arg": "x"}).startswith("Ferramenta desconhecida")
    assert run_challenge_tool("buscar_pistas", {"arg": "dragão"}).startswith("Nada encontrado")
    assert run_challenge_tool("buscar_pistas", {"arg": "  "}).startswith("Escreva")


@pytest.mark.parametrize(
    ("index", "answer", "correct"),
    [
        (0, "O Robô Z-9 está na Sala 3 e faltam 25 minutos.", True),
        (0, "SALA 3, faltam 25 minutos.", True),
        (0, "Ele está na Sala 3 e faltam 30 minutos.", False),
        (0, "Ele está na Sala 30 e faltam 25 minutos.", False),
        (0, "Na Sala 3 faltam 125 minutos.", False),
        (0, "", False),
        (1, "O ônibus 42 e a passagem custa R$ 54,00 no total.", True),
        (1, "O ônibus 142 custa R$ 54,00.", False),
        (1, "O ônibus 42 custa R$ 540,00.", False),
        (1, "O ônibus 42 custa R$ 45,00.", False),
        (2, "O cacto, com 0,7 litro durante 7 dias.", True),
        (2, "O cacto usará 700 ml.", True),
        (2, "O cacto usará 700 litros.", False),
        (2, "A samambaia usará 7 litros.", False),
    ],
)
def test_correcao_por_termos_esperados(index, answer, correct):
    assert check_solution(CHALLENGES[index], answer) is correct


def test_declaracoes_das_quatro_ferramentas():
    assert [item["name"] for item in AGENT_TOOL_DECLARATIONS] == [
        "buscar_pistas",
        "consultar_mapa",
        "verificar_horario",
        "calcular",
    ]
    for item in AGENT_TOOL_DECLARATIONS:
        parameters = item["parameters"]
        assert parameters["type"] == "object"
        assert parameters["required"] == list(parameters["properties"])


def test_passos_formatados_para_a_tela():
    rows = format_step_list(
        [
            {"type": "tool_call", "name": "calcular", "args": {"expressao": "60 - 35"}},
            {"type": "tool_result", "name": "calcular", "result": "25"},
            {"type": "tool_call", "name": "calcular", "args": {"expressao": 2}},
        ]
    )
    assert rows == [
        {"kind": "call", "line": '🔧 calcular("60 - 35")'},
        {"kind": "result", "line": "→ 25"},
        {"kind": "call", "line": "🔧 calcular(2)"},
    ]
