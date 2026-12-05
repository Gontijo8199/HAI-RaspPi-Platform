# Detectar objetos

O aluno aponta a câmera para a sala e vê caixas ao redor das coisas, com o nome
em português e a confiança (`Pessoa 91%`, `Garrafa 84%`…). A lista lateral
resume o que foi encontrado (`Pessoa × 2`).

Funciona de dois jeitos:

- **Detectar agora**: analisa o quadro atual da prévia (ou tira uma foto se a
  prévia não abriu) e mostra o resultado congelado.
- **Tempo real**: analisa o quadro mais recente a cada 0,4 s, em uma tarefa
  separada, enquanto a câmera continua aberta.

Os botões **30%**, **50%** e **70%** mudam a confiança mínima: baixar o limiar
mostra mais objetos (e mais erros), subir mostra só os mais certos. É o conceito
didático central da atividade.

## Como funciona

- `logic.py`: tradução das 80 classes COCO, decodificação da saída
  YOLOv8/YOLO11 (`[1, 84, N]` ou `[1, N, 84]`), supressão de caixas
  sobrepostas, resumo por classe e o desenho das caixas com OpenCV.
- `detector.py`: o YOLOv8n em ONNX no `onnxruntime` (CPU). O modelo roda
  localmente, sem rede depois do download.
- `controller.py` (`ObjectDetectorController`): prévia ao vivo, detecção única,
  tempo real, limiar e as propriedades que a tela lê (`photo`, `status`,
  `busy`, `realtime`, `threshold`, `detections`, `totalCount`, `live`).
- `module.py` (`ObjectDetectorModule`): carrega o detector na primeira detecção
  (numa thread) e o mantém entre as entradas. Fica indisponível no menu se a
  câmera estiver desativada.

## Modelo

O modelo não é versionado. Baixe uma vez (≈13 MB, precisa de internet):

```bash
python -m modules.detectar_objetos.detector --download
```

Ele fica em `models/yolov8n.onnx`. Sem o modelo, o módulo abre normalmente, mas a
primeira detecção mostra o comando acima na tela.

## Privacidade

As fotos e as detecções ficam só na memória e somem ao voltar ao menu. A câmera
fica aberta só enquanto o módulo está na tela.

## Testes

- `tests/test_detectar_objetos_logic.py`: NMS, decodificação, desenho e resumo.
- `tests/test_detectar_objetos_controller.py`: fluxo com câmera e detector
  simulados, tempo real, limiar, erros e chamadas depois da saída.
