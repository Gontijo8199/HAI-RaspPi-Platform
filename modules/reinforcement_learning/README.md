# Aprendizado por Reforço

Um Pac-Man simplificado num labirinto 9×7 aprende, por **Q-Learning**, a pegar
as **três moedas** sem encostar nos **dois fantasmas**. O aluno mexe na
**função de recompensa** e vê, na hora, como isso muda o que a IA aprende.

## O labirinto

- Célula inicial do Pac-Man: `(1, 1)`.
- Moedas: `(1, 7)`, `(5, 7)` e `(5, 5)`. O episódio só termina em vitória quando
  as três são pegas.
- Fantasma fixo: `(1, 4)`, no atalho de cima. Fantasma de patrulha: anda entre
  `(3, 3)`, `(2, 3)`, `(1, 3)` e `(2, 3)`.
- O atalho de cima leva ao lado direito em poucos passos; o caminho seguro dá a
  volta por baixo. Com **Evitar fantasma** ligado, o atalho mata; desligado, o
  fantasma é só decoração e a IA atravessa por cima.
- Estado do Q-Learning: célula `(linha, coluna)` + máscara das moedas que ainda
  faltam. A Q-table é `numpy` com shape `(7, 9, 8, 4)`, e treinar centenas de
  episódios é instantâneo no Raspberry Pi.

## Fantasmas

Com **Evitar fantasma** ligado, encostar em qualquer fantasma encerra o
episódio imediatamente: o agente morre, recebe `-30`, a tela mostra
`💥 Pegou o fantasma!` e o episódio **não** conta como vitória. Isso vale tanto
para entrar na casa do fantasma quanto para o fantasma de patrulha entrar na
casa do agente.

Com a recompensa desligada, o fantasma não machuca. A IA aprende a usar o
atalho e atravessa o meio — um jeito engraçado de mostrar que a recompensa é
que define o comportamento.

## Recompensas

| Componente | Valor | Padrão |
|---|---|---|
| Pegar moeda | `+10` por moeda | ligado |
| Evitar fantasma | `-30` e fim do episódio | ligado |
| Custo por passo | `-1` por ação | ligado |
| Passear (ir para longe da moeda mais próxima) | `+4` | desligado |
| Bater na parede | `-5` (sem sair do lugar) | ligado |

A recompensa de passear é a "armadilha pedagógica": ligada, ela compete com as
moedas e o Pac-Man aprende a circular sem rumo. Sem recompensa pelas moedas,
ele não tem motivo nenhum para buscá-las.

Três presets de um toque:

- **🏆 Ideal** — moedas, fantasma, passo e parede ligados; passear desligado.
- **🌀 Só passear** — moedas desligadas e passear ligado: o agente vagueia.
- **👻 Sem medo** — fantasma desligado: o caminho curto pelo meio vale a pena.

Mudar uma recompensa ou um preset **zera o treino**: a IA reaprende do zero com
a regra nova, em vez de misturar valores antigos.

## Curva de aprendizado

- **0 episódios**: a demo vagueia e morre no fantasma quase sempre.
- **+50 episódios**: ainda erra, morre algumas vezes e acerta só parte dos
  episódios.
- **+200 / +500 episódios**: com as recompensas equilibradas, aprende a desviar
  dos fantasmas e vence de forma consistente.

A exploração (ε) continua ajustável pelo controller; o valor padrão é 30%.

## Tela

- **Esquerda**: presets `🏆 Ideal`, `🌀 Só passear` e `👻 Sem medo`, mais
  toggles simples das cinco recompensas.
- **Centro**: labirinto arcade com fundo escuro, paredes, moedas douradas,
  fantasmas coloridos, Pac-Man amarelo, rastro, setas opcionais e aviso visual
  quando morre ou vence.
- **Direita**: `+50 ep`, `+200 ep`, `▶ Assistir`, `Passo`, `Reiniciar`, toggle
  `Setas` e cartão de progresso com episódios, taxa de vitória, fantasmas pegos
  e uma frase curta explicando o comportamento atual.
- **Assistir** anima a política aprendida, um passo a cada 220 ms, em laço.
- **Passo** avança um passo; **Reiniciar** zera Q-table, episódios e demo.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | labirinto, `RewardConfig` e `PacManQLearner` (Q-Learning com `numpy`); sem Qt | não |
| `controller.py` (`RLController`) | estado para a QML, slots de treino/animação/presets e o `QTimer` de 220 ms | sim (`QObject`) |
| `Page.qml` | controles, `Canvas` 9×7 e cartão de progresso | sim (QML) |
| `icon.svg` | ícone do cartão do menu | — |
| `module.py` (`RLModule`) | `id`, `title`, `summary` e ciclo de vida | não |
| `__init__.py` | exporta `RLModule` | — |

## Ciclo de vida

`enter()` cria o `RLController`; o QTimer só liga quando o aluno toca em
**Assistir**. `exit()` chama `close()`, que para o timer e faz todos os slots
ignorarem chamadas atrasadas da página. Nenhum serviço compartilhado é usado,
então o módulo abre mesmo sem chave de API, câmera ou microfone.

## Testes

- `tests/test_reinforcement_learning_logic.py`: labirinto e atalho, colisão com
  fantasma encerrando o episódio com penalidade, curva de 50/200/500 episódios,
  preset sem medo atravessando o atalho, passear sem pegar moedas, reset,
  setas da política e snapshot.
- `tests/test_reinforcement_learning_controller.py`: treino, passo, play/pause,
  recompensas, presets, epsilon, reset, grid com dois fantasmas e três moedas e
  `close()`.
