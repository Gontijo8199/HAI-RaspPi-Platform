# Você contra a IA

O aluno veste o papel de investigador: resolve uma missão chamando as mesmas
quatro ferramentas que um Agente de IA tem à disposição e, no fim, compara os
dois caminhos **lado a lado**.

## A atividade

Três missões, cada uma com pistas suficientes para chegar à resposta:

1. **O Mistério do Robô Perdido** — descobrir a sala do Robô Z-9 e quantos
   minutos restam de bateria depois de 35 minutos ligado.
2. **Planejando o Passeio** — achar o ônibus para o Museu da Ciência e calcular
   a passagem de ida e volta para 6 alunos.
3. **O Experimento da Estufa** — descobrir qual planta da Estufa B precisa de
   menos água e o total usado em 7 dias.

Na fase **Sua vez**, o aluno escolhe uma ferramenta, preenche o argumento (ou
toca numa sugestão) e vê cada chamada e resultado no histórico. Depois escreve
a resposta final.

Na fase **Comparação**, a mesma missão é enviada ao Agente de IA com as mesmas
ferramentas. A tela divide o espaço ao meio: à esquerda o Agente, à direita o
aluno, com passos, resposta, número de chamadas e o selo ✓/⚠.

## Ferramentas

| Ferramenta | O que faz |
|---|---|
| `buscar_pistas(consulta)` | procura nas fichas e relatórios locais |
| `consultar_mapa(local)` | consulta salas, rotas e locais |
| `verificar_horario(assunto)` | consulta horários, durações e preços |
| `calcular(expressao)` | calculadora segura baseada em `ast`, sem `eval()` |

As ferramentas são determinísticas e embutidas: não há acesso à internet nem
dados externos. O agente usa exatamente as mesmas pistas do aluno.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | missões, declarações das ferramentas, busca nas pistas, calculadora segura e correção por termos esperados | não |
| `controller.py` (`VsAgentController`) | estado das duas fases, histórico do aluno, chamada ao agente e comparação | sim (`QObject`) |
| `Page.qml` | fase de jogo e comparação 50%/50% | sim (QML) |
| `icon.svg` | ícone do cartão do menu | — |
| `module.py` (`VsAgentModule`) | registro e ciclo de vida; cancela a comparação na saída | não |

O módulo depende do cliente LLM compartilhado: sem chave configurada, o cartão
fica indisponível com o motivo de `services.llm_problem`.

## Testes

- `tests/test_contra_agente_logic.py`: calculadora segura (incluindo recusa de
  código), as quatro ferramentas nas três missões, ausência de pista e
  correção das respostas.
- `tests/test_contra_agente_controller.py`: jogo passo a passo, resposta vazia,
  comparação com `FakeLLM`, erro do LLM, nova missão, resultados atrasados e
  chamadas depois de `close()`.
