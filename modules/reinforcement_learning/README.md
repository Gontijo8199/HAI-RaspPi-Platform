# Aprendizado por Reforço

Um Pac-Man simplificado num labirinto 7×7 aprende, por **Q-Learning**, a pegar
a moeda sem encostar no fantasma. O aluno mexe na **função de recompensa** e na
**exploração (ε)** e vê, na hora, como isso muda o que a IA aprende.

## O labirinto

- Célula inicial do Pac-Man: `(1, 1)`.
- Moeda: `(5, 5)`. Fantasma fixo: `(3, 3)`.
- Passar pela casa do fantasma é o atalho (8 passos); o desvio seguro tem 10.
  Assim **Objetivo ideal** aprende a dar a volta e **Sem medo do fantasma**
  atravessa o meio.
- Estado do Q-Learning: só a célula `(linha, coluna)` — 49 estados por 4 ações.
  A Q-table é `numpy` com shape `(7, 7, 4)`, e treinar centenas de episódios é
  instantâneo no Raspberry Pi.

O fantasma não encerra o episódio: encostar nele custa `-20` e o Pac-Man
continua. Assim dá para comparar o atalho perigoso com o caminho seguro mais
longo, e a animação nunca "trava".

## Recompensas

| Componente | Valor | Padrão |
|---|---|---|
| Pegar moeda | `+10` (termina o episódio) | ligado |
| Evitar fantasma | `-20` por encostar | ligado |
| Custo por passo | `-1` por ação | ligado |
| Passear (ir para longe da moeda) | `+4` | desligado |
| Bater na parede | `-5` (sem sair do lugar) | ligado |

A recompensa de passear é a "armadilha pedagógica": ligada, ela compete com a
moeda e o Pac-Man aprende a circular sem rumo. Sem recompensa pela moeda, ele
não tem motivo nenhum para buscá-la.

Três presets de um toque:

- **Objetivo ideal** — moeda, fantasma, passo e parede ligados; passear desligado.
- **Só passear (ruim)** — moeda desligada e passear ligado: o agente vagueia.
- **Sem medo do fantasma** — fantasma desligado: o caminho curto pelo meio vale a pena.

Mudar uma recompensa ou um preset **zera o treino**: a IA reaprende do zero com
a regra nova, em vez de misturar valores antigos.

## Exploração (ε)

`Baixa 10%`, `Média 30%` e `Alta 70%`. Quanto maior o ε, mais o agente escolhe
ação aleatória durante o treino (explora) em vez de seguir o que já aprendeu
(aproveita). O valor vale para os próximos episódios treinados.

## Tela

- **+50 episódios** / **+300 episódios** treinam e atualizam as estatísticas.
- **▶ Assistir** / **⏸ Pausar** anima a política aprendida, um passo a cada
  220 ms, em laço.
- **Passo** avança um passo; **Reiniciar** zera Q-table, episódios e demo.
- **Mostrar setas** desenha em cada célula livre a melhor direção aprendida
  (`↑ ↓ ← →`).
- Legenda no cartão: `Pac-Man`, `Moeda` e `Fantasma`; com as setas ligadas,
  uma linha lembra que cada seta é a direção preferida pela IA.
- Painel lateral: episódios treinados, `Média (20 ep.)` (recompensa média com
  vírgula decimal), taxa de sucesso (moeda alcançada nos últimos 20) e uma
  frase explicando o comportamento atual.
- Trocar uma recompensa ou preset mostra `Regra alterada! Toque em +50 ou +300
  para a IA aprender de novo.` e zera o treino.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | labirinto, `RewardConfig` e `PacManQLearner` (Q-Learning com `numpy`); sem Qt | não |
| `controller.py` (`RLController`) | estado para a QML, slots de treino/animação/presets e o `QTimer` de 220 ms | sim (`QObject`) |
| `Page.qml` | controles, `Canvas` 7×7 e painel de estatísticas | sim (QML) |
| `icon.svg` | ícone do cartão do menu | — |
| `module.py` (`RLModule`) | `id`, `title`, `summary` e ciclo de vida | não |
| `__init__.py` | exporta `RLModule` | — |

## Ciclo de vida

`enter()` cria o `RLController`; o QTimer só liga quando o aluno toca em
**Assistir**. `exit()` chama `close()`, que para o timer e faz todos os slots
ignorarem chamadas atrasadas da página. Nenhum serviço compartilhado é usado,
então o módulo abre mesmo sem chave de API, câmera ou microfone.

## Testes

- `tests/test_reinforcement_learning_logic.py`: com `RewardConfig()` padrão,
  300 episódios chegam a ≥ 75% de sucesso e a demo alcança a moeda; com
  `coin=False, wander=True` o agente não prioriza a moeda; `reset()` zera tudo.
- `tests/test_reinforcement_learning_controller.py`: treino, passo, play/pause,
  recompensas, presets, epsilon, reset e `close()`.
