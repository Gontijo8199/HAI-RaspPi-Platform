# IA com Ferramentas

O aluno pergunta à IA sobre a fictícia **Escola Horizonte Azul** e decide
quais ferramentas ela pode usar:

- 📄 Busca em Documentos (`buscar_documentos`)
- 🧮 Calculadora (`calcular`)
- 📅 Agenda da Escola (`consultar_agenda`)

Sem as ferramentas certas a IA não tem como conhecer esses dados locais e
alucina. Ao ligá-las, ela consulta a base fictícia, calcula e acerta. A tela
mostra cada chamada de ferramenta, a resposta e um veredito automático.

## Estrutura

- `logic.py`: base fictícia (documentos e agenda), `safe_calculate` via `ast`
  (sem `eval`), `execute_tool`, declarações das ferramentas e as 3 missões.
- `controller.py` (`ToolsLabController`): estado da tela, toggles das
  ferramentas e a chamada a `LLMClient.generate_with_tools`.
- `module.py` (`ToolsLabModule`): registro no menu e cancelamento da tarefa
  ao sair.
- `Page.qml`: seleção da missão, ferramentas, passos, resposta e veredito.

## Missões

1. Tema e sala da Feira de Ciências (só documentos).
2. Total de 14 Combos Espaciais (documentos + calculadora).
3. Dia e vagas restantes da Oficina de Robótica (documentos + agenda +
   calculadora).

Usa o cliente LLM compartilhado e a mesma chave do chat. Sem chave, o cartão
aparece indisponível no menu.

## Testes

- `tests/test_ferramentas_llm_logic.py`
- `tests/test_ferramentas_llm_controller.py`
