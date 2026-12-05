# Peixe ou Lixo

Atividade de classificação inspirada no AI for Oceans (Code.org): o aluno
rotula figuras do oceano como **Peixe** ou **Lixo**, treina um classificador
com os próprios rótulos e vê a acurácia em 12 figuras novas. A ideia central é
que a IA aprende exatamente o que foi ensinado — inclusive quando o aluno
inverte os rótulos de propósito.

Ativo por padrão no menu. Não usa rede, credenciais, câmera nem microfone.

## Como funciona

1. **Rotular**: uma figura grande aparece no centro. O aluno toca em **Peixe**
   ou **Lixo**. O contador mostra quantos exemplos de cada classe já existem.
2. **Treinar IA**: liberado com pelo menos 1 peixe e 1 lixo. O `logic.py` treina
   um KNN em numpy sobre sete características de cada figura (forma oval,
   barbatana, cauda, aspecto retangular, cor, tamanho e contorno), padronizadas
   e ponderadas, e avalia em um conjunto fixo de 12 figuras (6 peixes e 6
   lixos).
3. **Resultados**: placar, mensagem pedagógica e grade com a previsão, a
   confiança e o selo de acerto de cada figura de teste.
   - Rótulos invertidos com alta confiança: a tela explica que a IA aprendeu
     ao contrário.
   - Menos de 8 exemplos: a tela avisa que a IA ainda fica em dúvida.
   - 80% ou mais com 8 exemplos: a tela celebra o padrão aprendido.
4. **Classificar mais**: volta a rotular mantendo todos os exemplos anteriores;
   a acurácia tende a subir. **Recomeçar** apaga tudo após confirmação.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | dataclasses, gerador determinístico `build_datasets` e `FishTrashSession` com o KNN em numpy | não |
| `controller.py` (`FishTrashController`) | estado da tela (`phase`, contadores, `currentItem`, `results`) e slots (`labelFish`, `labelTrash`, `train`, `classifyMore`, `reset`, `back`) | sim (`QObject`) |
| `Page.qml` | as duas fases da tela, botões, grade de resultados e `ConfirmDialog` | sim (QML) |
| `OceanCanvas.qml` | desenho dos peixes e lixos no Canvas a partir dos descritores | sim (QML) |
| `icon.svg` | ícone do cartão do menu | — |
| `module.py` (`FishTrashModule`) | `id`, `title`, `summary` e ciclo de vida | não |

## Recursos

O único recurso por entrada é o controller; rótulos e resultados ficam só na
memória. `exit()` fecha o controller, que passa a ignorar chamadas atrasadas da
página.

## Testes

- `tests/test_peixe_lixo_logic.py`: gerador determinístico, contagem e
  balanceamento dos conjuntos, acurácia alta com 14 rótulos corretos, rótulos
  invertidos derrubando a acurácia e preservação dos exemplos ao classificar
  mais.
- `tests/test_peixe_lixo_controller.py`: fluxo completo (rotular, recusa do
  treino sem as duas classes, treino, resultados, classificar mais, reset e
  chamadas depois de `close()`).
