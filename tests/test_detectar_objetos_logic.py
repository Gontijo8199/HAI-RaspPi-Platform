"""Lógica do módulo Detectar objetos (modules/detectar_objetos/logic.py), sem Qt."""

import cv2
import numpy as np

from modules.detectar_objetos.logic import (
    Detection,
    _label_place,
    decode_yolo_output,
    draw_detections,
    non_max_suppression,
    summarize_detections,
)


def jpeg(width=80, height=60) -> bytes:
    frame = np.full((height, width, 3), 127, dtype=np.uint8)
    ok, buffer = cv2.imencode(".jpg", frame)
    assert ok
    return buffer.tobytes()


def yolo_output(layout: str = "channels") -> np.ndarray:
    rows = []
    for center_x, center_y, size, label, score in (
        (320, 320, 100, 0, 0.90),
        (320, 320, 100, 39, 0.40),
        (325, 325, 100, 0, 0.70),
    ):
        row = np.zeros(84, dtype=np.float32)
        row[0:4] = (center_x, center_y, size, size)
        row[4 + label] = score
        rows.append(row)
    data = np.stack(rows, axis=1)[np.newaxis]
    return data if layout == "channels" else np.transpose(data, (0, 2, 1))


def test_nms_remove_sobrepostas_e_mantem_distantes():
    boxes = [[0, 0, 10, 10], [1, 1, 11, 11], [50, 50, 60, 60]]
    assert non_max_suppression(boxes, [0.9, 0.8, 0.7]) == [0, 2]
    assert non_max_suppression([], []) == []


def test_decodifica_yolov8_e_filtra_pelo_limiar():
    detections = decode_yolo_output(yolo_output(), 640, 640, 640, 0.5)
    assert len(detections) == 1
    person = detections[0]
    assert person.label == "Pessoa"
    assert abs(person.confidence - 0.90) < 1e-5
    assert (person.x1, person.y1, person.x2, person.y2) == (270, 270, 370, 370)
    assert person.color_hex.startswith("#")

    lower = decode_yolo_output(yolo_output(), 640, 640, 640, 0.3)
    assert [d.label for d in lower] == ["Pessoa", "Garrafa"]
    assert decode_yolo_output(yolo_output(), 640, 640, 640, 0.95) == []


def test_decodifica_layout_transposto():
    normal = decode_yolo_output(yolo_output(), 640, 640, 640, 0.5)
    transposed = decode_yolo_output(yolo_output("transposed"), 640, 640, 640, 0.5)
    assert transposed == normal


def test_decodifica_ssd():
    boxes = np.array([[[0.25, 0.25, 0.75, 0.75]]], dtype=np.float32)
    labels = np.array([[1]], dtype=np.float32)
    scores = np.array([[0.8]], dtype=np.float32)
    detections = decode_yolo_output((boxes, labels, scores), 100, 80, 300, 0.5)
    assert len(detections) == 1
    assert detections[0].label == "Pessoa"
    assert (detections[0].x1, detections[0].y1) == (25, 20)
    assert (detections[0].x2, detections[0].y2) == (75, 60)


def test_desenha_caixas_e_devolve_jpeg_valido():
    detections = [Detection("Pessoa", 0.9, 10, 10, 60, 40, "#2563eb")]
    drawn = draw_detections(jpeg(), detections)
    frame = cv2.imdecode(np.frombuffer(drawn, np.uint8), cv2.IMREAD_COLOR)
    assert frame is not None and frame.shape == (60, 80, 3)
    assert len(draw_detections(jpeg(), [])) > 0


def test_etiqueta_cabe_na_borda_direita_e_desce_no_topo():
    assert _label_place(600, 0, 100, 20, 640) == (540, 0)
    assert _label_place(600, 100, 100, 20, 640) == (540, 80)

    detections = [Detection("Pessoa", 0.89, 600, 0, 639, 100, "#2563eb")]
    drawn = draw_detections(jpeg(640, 480), detections)
    frame = cv2.imdecode(np.frombuffer(drawn, np.uint8), cv2.IMREAD_COLOR)
    assert frame is not None and frame.shape == (480, 640, 3)


def test_resume_por_classe_com_maior_confianca():
    detections = [
        Detection("Pessoa", 0.8, 0, 0, 10, 10, "#2563eb"),
        Detection("Pessoa", 0.9, 20, 20, 30, 30, "#2563eb"),
        Detection("Garrafa", 0.7, 40, 40, 50, 50, "#15803d"),
    ]
    rows = summarize_detections(detections)
    assert [(r["label"], r["count"], r["confidence"]) for r in rows] == [
        ("Pessoa", 2, 0.9),
        ("Garrafa", 1, 0.7),
    ]
