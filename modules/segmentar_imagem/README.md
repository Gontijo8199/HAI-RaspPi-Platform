# Segmentar imagem

O aluno vê a prévia da câmera, tira uma foto e o módulo separa a cena em
regiões coloridas com legenda em português. Tocar na foto destaca o objeto sob
o dedo, no estilo de uma segmentação por toque.

Funciona offline desde o primeiro uso: sem modelo baixado, a segmentação local
usa K-means sobre o filtro bilateral e os principais componentes conectados do
OpenCV. Com o modelo ONNX presente, os nomes das regiões viram classes
semânticas do PASCAL VOC (Fundo, Pessoa, Gato, Cachorro, Cadeira, Planta…).

## Modelo opcional

O arquivo `models/deeplabv3_mobilenetv3.onnx` não é versionado. Para baixar uma
vez (≈8 MB, precisa de internet):

```bash
python -m modules.segmentar_imagem.segmenter --download
```

Sem o arquivo, o módulo continua abrindo no modo local.

## Estrutura

| Arquivo | Papel | Depende do Qt |
|---|---|---|
| `logic.py` | `segment_automatic`, `segment_at_point` e `render_overlay`, com `numpy` e `cv2` | não |
| `segmenter.py` | `ImageSegmenter` (sessão ONNX quando o modelo existe) e o CLI `--download` | não |
| `controller.py` | `photo`, `status`, `busy`, `hasPhoto`, `viewMode`, `regions` e os slots da tela | sim |
| `Page.qml` | prévia/foto clicável, botões de modo, lista de regiões e status | sim |
| `module.py` | registro, `unavailable_reason` (exige câmera) e ciclo de vida | não |

## Modos de visualização

- **Sobreposta**: foto com as regiões coloridas por cima.
- **Máscara**: só as cores das regiões, sem a foto.
- **Original**: a foto sem pintura, para comparar.

**Nova foto** volta para a prévia ao vivo. A foto e os resultados ficam só na
memória; nada é gravado em disco.

## Testes

```bash
pytest tests/test_segmentar_imagem_logic.py tests/test_segmentar_imagem_controller.py -q
```

A lógica usa imagens sintéticas (dois blocos de cor, toque no centro e nas
bordas); o controller usa `FakeCamera` e confere captura, troca de modo,
segmentação por toque, nova foto, erro de câmera e chamadas depois de fechar.
