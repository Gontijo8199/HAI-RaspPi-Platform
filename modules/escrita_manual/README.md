# Ler escrita manual

O aluno desenha um dígito de 0 a 9 com o dedo (ou o mouse) e a rede neural
MNIST tenta reconhecer. O cartão da direita mostra o dígito previsto e a
confiança; abaixo, as dez barras mostram a probabilidade de cada número, com o
vencedor em verde.

## Como funciona

- `logic.py`: mantém a grade de 28×28 que é a entrada da rede. `paint_stroke`
  pinta um segmento suave e grosso (bom para o dedo no Raspberry Pi) e
  `preprocess_mnist` repete o preparo do dataset: recorta o dígito, encaixa em
  20×20 preservando a proporção, centraliza pelo centro de massa em 28×28,
  suaviza e normaliza `[0, 1]`.
- `classifier.py`: carrega o `mnist-12.onnx` no `onnxruntime` e aplica softmax
  nos logits. Roda localmente, sem rede.
- `controller.py` (`HandwritingController`): recebe os traços do quadro, roda a
  previsão em segundo plano ao soltar o dedo e expõe à tela `predictedDigit`,
  `predictedConfidence`, `hasInk`, `showGrid`, `status`, `error`,
  `probabilities` e `pixels` (a grade 28×28 achatada).
- `module.py` (`HandwritingModule`): carrega o modelo na primeira previsão, em
  thread, e o mantém entre as entradas.

## Modelo

O modelo não é versionado. Baixe uma vez (≈26 KB, precisa de internet):

```bash
python -m modules.escrita_manual.classifier --download
```

Ele fica em `models/mnist-12.onnx`. Sem o modelo, o módulo abre e o quadro
funciona, mas ao soltar o primeiro traço aparece o comando acima na tela.

## Grade 28×28

O botão **Ver grade 28×28** desenha as linhas da grade exatamente como a rede
enxerga: cada célula é um pixel da entrada. O traço é convertido para os 784
números que o modelo recebe, com a mesma centralização do MNIST.

## Privacidade

O desenho fica só na memória e some ao voltar ao menu. Nada é enviado para a
rede.

## Testes

- `tests/test_escrita_manual_logic.py`: traço, pré-processamento, softmax e
  formatação das previsões.
- `tests/test_escrita_manual_controller.py`: fluxo completo com classificador
  simulado, limpeza, grade, erro do modelo e chamadas depois da saída.
- `tests/test_escrita_manual_model.py`: o modelo de verdade baixa e reconhece
  dígitos sintéticos 0, 1, 7 e 8 (pulado se não foi baixado).
