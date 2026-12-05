# Como funciona a Difusão

Versão para a plataforma do Diffusion Explainer, pensada para a CPU do
Raspberry Pi 5: as cenas são desenhadas na hora em OpenCV e o cronograma real
de remoção de ruído é montado em 12 quadros. Nada de arquivo de imagem pesado
no repositório e nada de espera para animar.

## O que o aluno vê

Quatro cenas prontas (coelho, foguete, castelo e gato astronauta) começam como
ruído gaussiano puro e vão ficando nítidas passo a passo. O aluno pode animar,
avançar, voltar ou tocar em qualquer passo de 0 a 11. A tela mostra quanto de
ruído resta e o que está acontecendo naquela fase.

Com a chave da IA configurada, o aluno também descreve a própria cena, por
texto ou por voz (Whisper compartilhado), e a imagem do Gemini passa pelo mesmo
cronograma de 12 passos. Sem chave, os quatro exemplos continuam funcionando
offline e o módulo nunca fica indisponível no menu.

## Estrutura

- `logic.py`: presets, desenho das cenas, cronograma cosseno DDPM, geração dos
  quadros JPEG e descrição de cada passo. Sem Qt.
- `controller.py` (`DiffusionController`): estado da tela, QTimer da animação,
  ditado por voz e geração da imagem personalizada.
- `module.py` (`DiffusionModule`): ciclo de vida, tarefas e microfone.
- `Page.qml`: presets, prompt com microfone, imagem, barra de ruído e controles
  de passo/animação.

## Memória e privacidade

Os 12 quadros ficam só na memória (`ui.images`) e são descartados ao trocar de
cena ou ao sair do módulo. Nada é gravado em disco.

## Testes

- `tests/test_difusao_logic.py`
- `tests/test_difusao_controller.py`
