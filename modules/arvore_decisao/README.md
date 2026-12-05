# Árvores de Decisão

Mostra como uma árvore de decisão aprende regras ("Se Peso ≤ 18,5 kg → Gato")
e por que profundidade demais causa **overfitting**: a árvore decora exemplos
ruidosos do treino, fica enorme e piora em exemplos novos.

## A atividade

O aluno escolhe o dataset (**Animais** ou **Frutas**) e ajusta com os botões:

- **Profundidade máxima** (1 a 8): quantas perguntas a árvore pode encadear.
- **Mínimo por folha** (1 a 12): quantos exemplos uma folha precisa ter.

Para cada ajuste, a tela reajusta a árvore e mostra acurácia no treino, acurácia
no teste, número de folhas e um diagnóstico colorido:

| Diagnóstico | O que acontece |
|---|---|
| **Subajuste** | Profundidade 1: poucas perguntas, nem o treino é bem separado. |
| **Equilibrada ✓** | Profundidades 2–3: acurácia alta no treino e no teste. |
| **Overfitting ⚠** | Profundidade 7–8 com mínimo 1: treino ~100%, teste cai e a árvore cresce demais. |

**Sortear exemplo** pega um caso do conjunto de teste, mostra seus valores e
destaca em azul/verde o caminho percorrido da raiz até a folha. A previsão vem
com o rótulo real e um ✓ (acertou, verde) ou ✕ (errou, vermelho). Trocar a
profundidade mantém o exemplo e mostra como o caminho muda.

Os datasets são determinísticos e embutidos, com ruído realista só no treino:
é esse ruído que a árvore profunda decora. Nenhum dataset externo é baixado.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | CART com critério Gini (`fit_tree`, `predict_one`, `predict_batch`), layout normalizado (`tree_to_layout`), datasets e `diagnose_fit` | não |
| `controller.py` (`DecisionTreeController`) | propriedades de estado e métricas, nós/arestas prontos para o `Canvas` e slots `setDataset`, `setMaxDepth`, `setMinSamplesLeaf`, `testRandomSample`, `back` | sim (`QObject`) |
| `Page.qml` | controles, cartões de métricas, painel do exemplo e árvore desenhada em `Canvas` | sim (QML) |
| `icon.svg` | ícone do cartão do menu | — |
| `module.py` (`DecisionTreeModule`) | `id`, `title`, `summary` e ciclo de vida | não |
| `__init__.py` | exporta `DecisionTreeModule` | — |

O controller é o único recurso por entrada: não há timers, rede ou hardware.
`exit()` fecha o controller, que passa a ignorar chamadas atrasadas da página.

## Testes

- `tests/test_arvore_decisao_logic.py`: subajuste em profundidade 1,
  equilíbrio em 3, overfitting mensurável em 8, layout sem sobreposição,
  caminho da raiz à folha e diagnósticos.
- `tests/test_arvore_decisao_controller.py`: troca de dataset, limites dos
  steppers, sorteio de exemplo e chamadas depois de `close()`.
