"""Lógica do módulo IA com Ferramentas: calculadora, base local e verificação."""

import pytest

from modules.ferramentas_llm.logic import (
    MISSIONS,
    TOOL_DEFINITIONS,
    CalculationError,
    evaluate_answer,
    execute_tool,
    safe_calculate,
    selected_declarations,
)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2 + 3", "5"),
        ("14 * 13.5", "189"),
        ("(2 + 3) * 4", "20"),
        ("10 / 4", "2.5"),
        ("-3 + 5", "2"),
        ("1.5 + 2.25", "3.75"),
    ],
)
def test_safe_calculate_contas_validas(expression, expected):
    assert safe_calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    ["1 / 0", "__import__('os')", "2 ** 3", "abs(-2)", "x + 1", "2; 3", ""],
)
def test_safe_calculate_recusa_o_que_nao_e_conta_simples(expression):
    with pytest.raises(CalculationError):
        safe_calculate(expression)


def test_buscar_documentos_encontra_a_feira():
    text = execute_tool("buscar_documentos", {"termo": "feira"})
    assert "Planetas e Robôs" in text
    assert "Sala 204" in text


def test_buscar_documentos_encontra_o_combo_espacial():
    text = execute_tool("buscar_documentos", {"termo": "combo espacial"})
    assert "13,50" in text


def test_consultar_agenda_encontra_a_oficina():
    text = execute_tool("consultar_agenda", {"evento": "oficina"})
    assert "quinta-feira" in text
    assert "15h" in text


def test_calcular_pela_ferramenta():
    assert execute_tool("calcular", {"expressao": "14 * 13.5"}) == "189"


def test_ferramenta_desconhecida_e_recusada():
    assert "desconhecida" in execute_tool("abrir_porta", {})


def test_selected_declarations_respeita_os_toggles():
    assert selected_declarations(False, False, False) == []

    names = [item["name"] for item in selected_declarations(True, True, False)]
    assert names == ["buscar_documentos", "calcular"]

    assert selected_declarations(True, True, True) == TOOL_DEFINITIONS


def test_avaliacao_correta_com_ferramentas():
    result = evaluate_answer(
        MISSIONS[0], "O tema é Planetas e Robôs, na Sala 204.", ["buscar_documentos"]
    )
    assert result["correct"]
    assert result["verdict"] == "✓ Resposta correta!"
    assert "ferramenta" in result["lesson"]


def test_avaliacao_ignora_acentos():
    result = evaluate_answer(MISSIONS[0], "planetas e robos na sala 204", [])
    assert result["correct"]


def test_avaliacao_incorreta_sem_ferramentas_explica_a_alucinacao():
    result = evaluate_answer(MISSIONS[1], "O total é R$ 25,00.", [])
    assert not result["correct"]
    assert result["verdict"].startswith("⚠")
    assert "alucinou" in result["lesson"]


def test_safe_calculate_aceita_virgula_decimal():
    assert safe_calculate("14 * 13,50") == "189"


@pytest.mark.parametrize("expression", ["1e309", "1+" * 500 + "1"])
def test_safe_calculate_recusa_overflow_e_expressao_longa(expression):
    with pytest.raises(CalculationError):
        safe_calculate(expression)


@pytest.mark.parametrize(
    ("mission_index", "answer"),
    [
        (0, "O tema é Planetas e Robôs, na Sala 2040."),
        (1, "O total é R$ 1890,00."),
        (2, "A oficina acontece na quinta-feira, às 13h."),
    ],
)
def test_avaliacao_nao_aceita_numero_dentro_de_outro(mission_index, answer):
    mission = MISSIONS[mission_index]
    result = evaluate_answer(mission, answer, mission.required_tools)
    assert not result["correct"]


@pytest.mark.parametrize(
    "answer",
    ["O total é 189.", "O total é R$ 189,00.", "O total é 189.00."],
)
def test_avaliacao_aceita_formatos_do_189(answer):
    result = evaluate_answer(MISSIONS[1], answer, MISSIONS[1].required_tools)
    assert result["correct"]


def test_avaliacao_sem_resposta_avisa():
    result = evaluate_answer(MISSIONS[0], "   ", [])
    assert not result["correct"]
    assert "não devolveu uma resposta" in result["lesson"]
    assert "Busca em Documentos" in result["lesson"]


def test_resposta_certa_sem_ferramenta_avisa_que_foi_chute():
    result = evaluate_answer(MISSIONS[1], "O total é R$ 189,00.", ["buscar_documentos"])
    assert "chutou" in result["lesson"]
    assert "Calculadora" in result["lesson"]
