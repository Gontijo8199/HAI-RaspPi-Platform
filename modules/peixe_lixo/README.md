# Peixe ou Lixo

Atividade de classificação inspirada no AI for Oceans (Code.org): o aluno
rotula figuras do oceano como **Peixe** ou **Lixo**, treina um classificador
com os próprios rótulos e vê a acurácia em 16 figuras novas. A ideia central é
que a IA aprende exatamente o que foi ensinado — inclusive quando o aluno
inverte os rótulos de propósito — e que poucos exemplos deixam a IA insegura.

Ativo por padrão no menu. Não usa rede, credenciais, câmera nem microfone.

## Como funciona

1. **Rotular**: uma figura grande aparece no centro da máquina subaquática. O
   aluno toca em **É Peixe** ou **É Lixo**. O cabeçalho mostra quantos
   exemplos de cada classe já existem e a fila discreta mostra os próximos.
2. **Treinar IA**: liberado com pelo menos 1 peixe e 1 lixo, mas o aviso pede 2
   de cada. O `logic.py` treina uma regressão logística em numpy com os rótulos
   do aluno (SGD, mini-lotes de 2 e 3 épocas), padroniza dez características
   visuais e avalia em um conjunto de 16 figuras que nunca apareceu no treino.
3. **Resultados**: placar, mensagem pedagógica e grade com a previsão, a
   confiança e o selo de acerto de cada figura nova.
   - Rótulos invertidos com muitos exemplos: a tela explica que a IA aprendeu
     ao contrário.
   - 5 peixes e 5 lixos: a acurácia fica baixa/moderada (por volta de 45%–72%),
     porque o modelo ainda não viu variedade suficiente.
   - 20–30 exemplos variados: a acurácia sobe para 80% ou mais.
4. **Ensinar mais**: volta a rotular mantendo todos os exemplos anteriores;
   **Recomeçar** apaga tudo após confirmação.

## Banco de figuras

- **Treino**: 60 figuras (30 peixes e 30 lixos) em rajadas aleatórias de 1 a 4
  itens da mesma classe, sorteadas de forma determinística a cada partida.
- **Teste**: 16 figuras (8 peixes e 8 lixos), com IDs diferentes dos itens de
  treino. A avaliação nunca usa os mesmos exemplos que o aluno rotulou.
- **Peixes**: três formatos (redondo, normal e alongado), dez cores, listras
  opcionais, tamanhos variados, nadadeira, cauda e olho.
- **Lixos**: garrafa, lata, sacola, chinelo, caixa, canudo e pneu, também com
  as dez cores e tamanhos variados. As cores se sobrepõem às dos peixes de
  propósito, então cor sozinha não resolve a tarefa.
- **Dez características**: forma oval, nadadeira, cauda, olho, cor quente,
  proporção, listras, contorno suave, tamanho e brilho.
- **Sobreposição proposital**: peixes também variam formato, brilho e detalhes,
  e alguns lixos têm cauda, olho ou nadadeira aparente. Só com muitos exemplos
  a fronteira entre as classes fica clara.
- **Passos de gradiente**: com mini-lotes de 2 e 3 épocas, o número de passos
  cresce com o dataset rotulado. Com poucos exemplos o modelo aprende devagar;
  com muitos, a acurácia sobe de forma real.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | dataclasses, gerador determinístico `build_datasets` e `FishTrashSession` com a regressão logística em numpy | não |
| `controller.py` (`FishTrashController`) | estado da tela (`phase`, contadores, `currentItem`, fila, `results`) e slots (`labelFish`, `labelTrash`, `train`, `classifyMore`, `reset`, `back`) | sim (`QObject`) |
| `Page.qml` | máquina subaquática, botões integrados, fila, resultados e `ConfirmDialog` | sim (QML) |
| `OceanCanvas.qml` | desenho dos peixes e dos sete tipos de lixo no Canvas a partir dos descritores | sim (QML) |
| `icon.svg` | ícone do cartão do menu | — |
| `module.py` (`FishTrashModule`) | `id`, `title`, `summary` e ciclo de vida | não |

## Recursos

O único recurso por entrada é o controller; rótulos e resultados ficam só na
memória. `exit()` fecha o controller, que passa a ignorar chamadas atrasadas da
página.

## Testes

- `tests/test_peixe_lixo_logic.py`: banco grande e separado, variedade de
  peixes/lixos e cores compartilhadas, acurácia moderada com poucos exemplos,
  acurácia alta com muitos, rótulos invertidos, confiança e preservação dos
  exemplos ao classificar mais.
- `tests/test_peixe_lixo_controller.py`: fluxo completo (rotular, recusa do
  treino sem as duas classes, aviso com poucos exemplos, treino, resultados,
  classificar mais, reset e chamadas depois de `close()`).
