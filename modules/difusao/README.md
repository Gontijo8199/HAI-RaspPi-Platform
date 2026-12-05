# Como funciona a Difusão

Versão 100% offline para a CPU do Raspberry Pi 5: o aluno escolhe um prompt
pronto e vê a imagem nascer do ruído passo a passo, sem chamar a IA e sem
esperar download. Nada de campo de texto, microfone ou geração sob demanda.

## O que o aluno vê

As trajetórias são quadros já prontos, carregados do disco. O aluno pode
animar, avançar, voltar ou tocar em qualquer passo. A tela mostra quanto de
ruído resta, a explicação daquela fase e um selo dizendo se a trajetória é real
(`Trajetória real (offline)`) ou um exemplo desenhado localmente
(`Exemplo local (offline)`).

## Trajetórias reais no PC forte

Para usar imagens de verdade, gere as trajetórias num computador com GPU e
copie a pasta para o Raspberry Pi:

```bash
python tools/generate_diffusion_trajectories.py --output models/diffusion_trajectories --steps 12
```

O script usa `diffusers` e `torch` (que não entram no `requirements.txt` do
Pi) e grava:

```
models/diffusion_trajectories/
  manifest.json
  coelho/
    step_00.jpg
    step_01.jpg
    ...
    step_11.jpg
```

O `manifest.json` tem uma lista de cenas:

```json
[{"id": "coelho", "title": "Coelho na floresta", "prompt": "..."}]
```

Ao abrir o módulo, `logic.py` lê o `manifest.json`, aceita as cenas com pelo
menos dois arquivos `step_*.jpg` ou `step_*.png` e carrega os bytes do disco.
Qualquer quantidade de passos funciona (10, 12, 16…). Se a pasta não existir ou
não tiver nenhuma cena válida, entram os quatro exemplos embutidos (coelho,
foguete, castelo e gato), desenhados em OpenCV e animados no cronograma
cosseno de 12 passos. O módulo nunca fica indisponível no menu.

## Estrutura

- `logic.py`: descoberta das trajetórias (`manifest.json`), leitura dos bytes,
  desenho das cenas embutidas, cronograma cosseno e descrição de cada passo.
  Sem Qt.
- `controller.py` (`DiffusionController`): estado da tela, QTimer da animação e
  quadros em memória.
- `module.py` (`DiffusionModule`): ciclo de vida; `exit()` libera os quadros.
- `Page.qml`: prompts prontos, imagem, barra de ruído e controles de
  passo/animação.

## Memória e privacidade

Os quadros ficam só na memória (`ui.images`) e são descartados ao trocar de
cena ou ao sair do módulo. Nada é gravado em disco em tempo de execução.

## Testes

- `tests/test_difusao_logic.py`
- `tests/test_difusao_controller.py`
