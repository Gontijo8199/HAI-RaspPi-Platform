"""
Regra da detecção de objetos: decodifica a saída do modelo, elimina caixas
repetidas e desenha o resultado na foto. Sem Qt: só numpy e OpenCV, testável
direto em tests/test_detectar_objetos_logic.py.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ui import theme

COCO_LABELS_PT = {
    "person": "Pessoa",
    "bicycle": "Bicicleta",
    "car": "Carro",
    "motorcycle": "Moto",
    "airplane": "Avião",
    "bus": "Ônibus",
    "train": "Trem",
    "truck": "Caminhão",
    "boat": "Barco",
    "traffic light": "Semáforo",
    "fire hydrant": "Hidrante",
    "stop sign": "Placa de pare",
    "parking meter": "Parquímetro",
    "bench": "Banco",
    "bird": "Pássaro",
    "cat": "Gato",
    "dog": "Cachorro",
    "horse": "Cavalo",
    "sheep": "Ovelha",
    "cow": "Vaca",
    "elephant": "Elefante",
    "bear": "Urso",
    "zebra": "Zebra",
    "giraffe": "Girafa",
    "backpack": "Mochila",
    "umbrella": "Guarda-chuva",
    "handbag": "Bolsa",
    "tie": "Gravata",
    "suitcase": "Mala",
    "frisbee": "Frisbee",
    "skis": "Esqui",
    "snowboard": "Snowboard",
    "sports ball": "Bola",
    "kite": "Pipa",
    "baseball bat": "Taco de beisebol",
    "baseball glove": "Luva de beisebol",
    "skateboard": "Skate",
    "surfboard": "Prancha",
    "tennis racket": "Raquete",
    "bottle": "Garrafa",
    "wine glass": "Taça",
    "cup": "Xícara",
    "fork": "Garfo",
    "knife": "Faca",
    "spoon": "Colher",
    "bowl": "Tigela",
    "banana": "Banana",
    "apple": "Maçã",
    "sandwich": "Sanduíche",
    "orange": "Laranja",
    "broccoli": "Brócolis",
    "carrot": "Cenoura",
    "hot dog": "Cachorro-quente",
    "pizza": "Pizza",
    "donut": "Rosquinha",
    "cake": "Bolo",
    "chair": "Cadeira",
    "couch": "Sofá",
    "potted plant": "Vaso de planta",
    "bed": "Cama",
    "dining table": "Mesa",
    "toilet": "Vaso sanitário",
    "tv": "Televisão",
    "laptop": "Notebook",
    "mouse": "Mouse",
    "remote": "Controle remoto",
    "keyboard": "Teclado",
    "cell phone": "Celular",
    "microwave": "Micro-ondas",
    "oven": "Forno",
    "toaster": "Torradeira",
    "sink": "Pia",
    "refrigerator": "Geladeira",
    "book": "Livro",
    "clock": "Relógio",
    "vase": "Vaso",
    "scissors": "Tesoura",
    "teddy bear": "Urso de pelúcia",
    "hair drier": "Secador de cabelo",
    "toothbrush": "Escova de dentes",
}

_LABELS = tuple(COCO_LABELS_PT.values())
_PALETTE = (theme.BLUE, theme.GREEN, theme.RED, theme.BLUE_DARK, theme.GREEN_DARK, theme.RED_DARK)
_COLORS = {name: _PALETTE[i % len(_PALETTE)] for i, name in enumerate(_LABELS)}
_CLASSES = len(_LABELS)


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    x1: int
    y1: int
    x2: int
    y2: int
    color_hex: str


def non_max_suppression(boxes, scores, iou_threshold: float = 0.45) -> list[int]:
    """Índices das caixas que sobram, da maior para a menor confiança."""
    boxes = np.asarray(boxes, dtype=np.float32)
    scores = np.asarray(scores, dtype=np.float32)
    if boxes.size == 0:
        return []
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    order = scores.argsort()[::-1]
    keep: list[int] = []
    while order.size:
        current = int(order[0])
        keep.append(current)
        rest = order[1:]
        if rest.size == 0:
            break
        xx1 = np.maximum(x1[current], x1[rest])
        yy1 = np.maximum(y1[current], y1[rest])
        xx2 = np.minimum(x2[current], x2[rest])
        yy2 = np.minimum(y2[current], y2[rest])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        union = areas[current] + areas[rest] - inter
        iou = inter / np.maximum(union, 1e-9)
        order = rest[iou <= iou_threshold]
    return keep


def decode_yolo_output(
    output, img_w: int, img_h: int, input_size: int, conf_threshold: float
) -> list[Detection]:
    """Detecções acima do limiar. Aceita YOLOv8/YOLO11 ([1, 84, N] ou [1, N, 84])
    e a saída SSD (boxes, labels, scores), com rótulos SSD em base 1."""
    if isinstance(output, (tuple, list)):
        return _decode_ssd(output, img_w, img_h, conf_threshold)
    data = np.asarray(output, dtype=np.float32)
    if data.ndim == 3:
        data = data[0]
    if data.ndim != 2:
        return []
    if data.shape[1] != 4 + _CLASSES and data.shape[0] == 4 + _CLASSES:
        data = data.T
    if data.shape[1] < 5:
        return []
    scores = data[:, 4:]
    best = scores.argmax(axis=1)
    confidence = scores[np.arange(len(data)), best]
    mask = confidence >= conf_threshold
    if not mask.any():
        return []
    data, best, confidence = data[mask], best[mask], confidence[mask]
    scale_x = img_w / input_size
    scale_y = img_h / input_size
    cx, cy, width, height = (data[:, i] for i in range(4))
    boxes = np.stack(
        [
            np.clip((cx - width / 2) * scale_x, 0, img_w),
            np.clip((cy - height / 2) * scale_y, 0, img_h),
            np.clip((cx + width / 2) * scale_x, 0, img_w),
            np.clip((cy + height / 2) * scale_y, 0, img_h),
        ],
        axis=1,
    )
    detections: list[Detection] = []
    for label in np.unique(best):
        chosen = np.flatnonzero(best == label)
        kept = non_max_suppression(boxes[chosen], confidence[chosen])
        for i in kept:
            index = int(chosen[i])
            detections.append(_make(int(label), float(confidence[index]), boxes[index]))
    detections.sort(key=lambda det: det.confidence, reverse=True)
    return detections


def draw_detections(jpeg: bytes, detections: list[Detection]) -> bytes:
    """JPEG com as caixas e as etiquetas desenhadas."""
    import cv2

    frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        return jpeg
    height, width = frame.shape[:2]
    side = min(width, height)
    thickness = max(1, round(side / 320))
    font_scale = max(0.5, side / 900)
    for det in detections:
        x1, y1 = max(0, det.x1), max(0, det.y1)
        x2, y2 = min(width - 1, det.x2), min(height - 1, det.y2)
        if x2 <= x1 or y2 <= y1:
            continue
        color = _bgr(det.color_hex)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
        text = f"{det.label} {round(det.confidence * 100)}%"
        (text_w, text_h), baseline = cv2.getTextSize(
            text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness
        )
        label_w = min(text_w + 8, width)
        label_h = text_h + baseline + 6
        label_x, label_y = _label_place(x1, y1, label_w, label_h, width)
        text_y = min(height - 1, label_y + text_h + 3)
        cv2.rectangle(frame, (label_x, label_y), (label_x + label_w, label_y + label_h), color, -1)
        cv2.putText(
            frame,
            text,
            (label_x + 4, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA,
        )
    ok, buffer = cv2.imencode(".jpg", frame)
    return buffer.tobytes() if ok else jpeg


def summarize_detections(detections: list[Detection]) -> list[dict[str, object]]:
    """Uma linha por classe: quantas caixas e a maior confiança."""
    groups: dict[str, dict[str, object]] = {}
    for det in detections:
        row = groups.setdefault(
            det.label,
            {"label": det.label, "count": 0, "confidence": 0.0, "color": det.color_hex},
        )
        row["count"] = int(row["count"]) + 1
        row["confidence"] = max(float(row["confidence"]), det.confidence)
    return sorted(groups.values(), key=lambda row: (-int(row["count"]), -float(row["confidence"])))


def _make(label: int, confidence: float, box) -> Detection:
    name = _LABELS[label] if 0 <= label < _CLASSES else f"Objeto {label + 1}"
    return Detection(
        label=name,
        confidence=confidence,
        x1=int(box[0]),
        y1=int(box[1]),
        x2=int(box[2]),
        y2=int(box[3]),
        color_hex=_COLORS.get(name, _PALETTE[label % len(_PALETTE)]),
    )


def _decode_ssd(output, img_w: int, img_h: int, conf_threshold: float) -> list[Detection]:
    boxes, labels, scores = (np.asarray(part, dtype=np.float32) for part in output[:3])
    boxes, labels, scores = boxes[0], labels[0], scores[0]
    mask = scores >= conf_threshold
    if not mask.any():
        return []
    boxes, labels, scores = boxes[mask], labels[mask], scores[mask]
    corners = np.stack(
        [
            np.clip(boxes[:, 1] * img_w, 0, img_w),
            np.clip(boxes[:, 0] * img_h, 0, img_h),
            np.clip(boxes[:, 3] * img_w, 0, img_w),
            np.clip(boxes[:, 2] * img_h, 0, img_h),
        ],
        axis=1,
    )
    detections: list[Detection] = []
    for label in np.unique(labels):
        chosen = np.flatnonzero(labels == label)
        kept = non_max_suppression(corners[chosen], scores[chosen])
        for i in kept:
            index = int(chosen[i])
            detection = _make(int(label) - 1, float(scores[index]), corners[index])
            detections.append(detection)
    detections.sort(key=lambda det: det.confidence, reverse=True)
    return detections


def _label_place(x1: int, y1: int, label_w: int, label_h: int, width: int) -> tuple[int, int]:
    label_x = max(0, min(x1, width - label_w))
    label_y = y1 - label_h if y1 >= label_h else y1
    return label_x, label_y


def _bgr(color_hex: str) -> tuple[int, int, int]:
    value = int(color_hex.lstrip("#"), 16)
    return value & 0xFF, (value >> 8) & 0xFF, (value >> 16) & 0xFF
