# Próxima Palavra

Inspirado no [Transformer Explainer](https://poloclub.github.io/transformer-explainer/):
o aluno vê e participa da resposta de um LLM palavra a palavra, adivinhando ou
explorando as probabilidades da próxima palavra.

## Como funciona

1. O aluno escolhe uma frase pronta ou escreve/fala o começo do texto (o
   microfone usa o ditado por voz compartilhado, `stt/dictation.py`).
2. **Adivinhar**: a IA devolve as 5 palavras mais prováveis via
   `LLMClient.next_token_probs`; as opções aparecem embaralhadas e sem
   porcentagens. O aluno adivinha, vê as probabilidades, o acerto ou erro e o
   placar (acertos, erros e sequência). "Próxima palavra" acrescenta ao texto a
   escolha da IA e pede a próxima previsão.
3. **Explorar**: as probabilidades aparecem em barras desde o início. O
   controle de temperatura (`0.3`, `1.0`, `1.8`) reaplica o softmax localmente
   com `apply_temperature`, sem outra chamada à API. Tocar numa palavra a
   acrescenta ao texto e pede a próxima previsão.

## Estrutura

- `logic.py`: presets, `apply_temperature`, `append_word`, `evaluate_guess` e
  `shuffle_for_quiz`, sem Qt.
- `controller.py` (`NextWordController`): estado da tela, previsões, placar,
  modos, temperatura e ditado por voz.
- `module.py` (`NextWordModule`): registro no menu, ciclo de vida e
  cancelamento da tarefa em `exit()`.
- `Page.qml`: layout 1024 × 600 com o texto em construção, os cinco cartões de
  palavras e as barras de probabilidade.

## Privacidade

O texto e as probabilidades ficam só na memória e somem ao voltar ao menu.

## Testes

- `tests/test_proxima_palavra_logic.py`
- `tests/test_proxima_palavra_controller.py`
