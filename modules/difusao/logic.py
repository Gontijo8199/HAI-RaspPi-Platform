"""
Regra do módulo "Como funciona a Difusão": trajetórias pré-computadas e ruído.

Sem Qt: as trajetórias reais vêm dos JPEGs em models/diffusion_trajectories/;
sem elas, as cenas embutidas são desenhadas em OpenCV e o cronograma cosseno
monta 12 quadros, do ruído puro à imagem limpa.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

TOTAL_STEPS = 12
SIZE = 320
_JPEG_QUALITY = 95
_COSINE_S = 0.008
DEFAULT_TRAJECTORIES_DIR = Path(__file__).resolve().parents[2] / "models" / "diffusion_trajectories"
_STEP_FILE = re.compile(r"step_(\d+)\.(?:jpg|png)", re.IGNORECASE)


@dataclass
class TrajectoryPreset:
    id: str
    title: str
    prompt: str
    source: str
    frame_paths: tuple[Path, ...] = ()


BUNDLED_PRESETS: tuple[TrajectoryPreset, ...] = (
    TrajectoryPreset(
        "coelho",
        "Coelho na floresta",
        "um coelho fofo na floresta, com orelhas longas, grama e céu azul",
        "bundled",
    ),
    TrajectoryPreset(
        "foguete",
        "Foguete no espaço",
        "um foguete colorido no espaço, com estrelas e um planeta",
        "bundled",
    ),
    TrajectoryPreset(
        "castelo",
        "Castelo nas nuvens",
        "um castelo nas nuvens, com torres altas e bandeiras",
        "bundled",
    ),
    TrajectoryPreset(
        "gato",
        "Gato astronauta",
        "um gatinho astronauta com capacete espacial flutuando na lua",
        "bundled",
    ),
)

_STARS = [
    (26, 32),
    (62, 74),
    (104, 28),
    (148, 58),
    (205, 26),
    (248, 92),
    (286, 40),
    (46, 140),
    (92, 118),
    (288, 150),
    (20, 216),
    (300, 214),
    (120, 286),
    (230, 300),
]


def render_preset_image(preset_id: str, size: int = SIZE) -> np.ndarray:
    drawer = {
        "coelho": _coelho,
        "foguete": _foguete,
        "castelo": _castelo,
        "gato": _gato,
    }.get(preset_id)
    if drawer is None:
        raise ValueError(f"Cena desconhecida: {preset_id}")
    image = drawer()
    if size != SIZE:
        image = cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA)
    return image


def cosine_alpha_bars(steps: int = TOTAL_STEPS) -> list[float]:
    span = max(1, steps - 1)
    angles = (np.linspace(span, 0.0, steps) / span + _COSINE_S) / (1.0 + _COSINE_S)
    bars = np.cos(angles * math.pi / 2.0) ** 2
    bars = bars / math.cos(_COSINE_S / (1.0 + _COSINE_S) * math.pi / 2.0) ** 2
    return [float(np.clip(value, 0.0, 1.0)) for value in bars]


def build_denoising_frames(
    image_bgr: np.ndarray, steps: int = TOTAL_STEPS, seed: int = 7
) -> list[bytes]:
    rng = np.random.default_rng(seed)
    clean = np.asarray(image_bgr, dtype=np.float32)
    noise = rng.normal(128.0, 70.0, clean.shape).astype(np.float32)
    frames = []
    for alpha in cosine_alpha_bars(steps):
        frame = np.clip(alpha * clean + (1.0 - alpha) * noise, 0, 255).astype(np.uint8)
        ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, _JPEG_QUALITY])
        if not ok:
            raise ValueError("Não consegui montar os quadros da difusão.")
        frames.append(buffer.tobytes())
    return frames


def discover_presets(trajectories_dir: Path = DEFAULT_TRAJECTORIES_DIR) -> list[TrajectoryPreset]:
    found = _scan_trajectories(Path(trajectories_dir))
    return found or list(BUNDLED_PRESETS)


def _scan_trajectories(root: Path) -> list[TrajectoryPreset]:
    try:
        entries = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(entries, list):
        return []
    presets = [preset for entry in entries if (preset := _preset_from_entry(root, entry))]
    return presets


def _preset_from_entry(root: Path, entry: object) -> TrajectoryPreset | None:
    if not isinstance(entry, dict):
        return None
    preset_id = str(entry.get("id", "")).strip()
    if not preset_id:
        return None
    frames = sorted(
        (path for path in (root / preset_id).glob("step_*") if _STEP_FILE.fullmatch(path.name)),
        key=_step_number,
    )
    if len(frames) < 2:
        return None
    title = str(entry.get("title") or preset_id)
    prompt = str(entry.get("prompt") or title)
    return TrajectoryPreset(preset_id, title, prompt, "precomputed", tuple(frames))


def _step_number(path: Path) -> int:
    match = _STEP_FILE.fullmatch(path.name)
    return int(match.group(1)) if match else -1


def load_trajectory_frames(preset: TrajectoryPreset) -> list[bytes]:
    if preset.frame_paths:
        return [path.read_bytes() for path in preset.frame_paths]
    return build_denoising_frames(render_preset_image(preset.id), seed=_scene_seed(preset.prompt))


def step_description(step: int, total: int = TOTAL_STEPS) -> tuple[int, str]:
    if total <= 1:
        return 0, "Detalhes finais limpos!"
    step = max(0, min(total - 1, int(step)))
    alpha = cosine_alpha_bars(total)[step]
    noise_pct = round((1.0 - alpha) * 100)
    ratio = step / (total - 1) if total > 1 else 1.0
    if step == 0:
        hint = "Começo: só ruído aleatório."
    elif ratio < 0.34:
        hint = "Formas grandes aparecendo."
    elif ratio < 0.8:
        hint = "Cores e silhueta definidas."
    else:
        hint = "Detalhes finais limpos!"
    return noise_pct, hint


def _scene_seed(text: str) -> int:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def _sky(top: tuple[int, int, int], bottom: tuple[int, int, int]) -> np.ndarray:
    ramp = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None, None]
    top_color = np.array(top, dtype=np.float32)
    bottom_color = np.array(bottom, dtype=np.float32)
    column = (top_color * (1.0 - ramp) + bottom_color * ramp).astype(np.uint8)
    return np.repeat(column, SIZE, axis=1)


def _cloud(image: np.ndarray, x: int, y: int, scale: float = 1.0) -> None:
    color = (255, 255, 255)
    radius = int(17 * scale)
    cv2.circle(image, (x, y), radius, color, -1, cv2.LINE_AA)
    cv2.circle(image, (x - int(19 * scale), y + int(5 * scale)), radius - 3, color, -1, cv2.LINE_AA)
    cv2.circle(image, (x + int(20 * scale), y + int(4 * scale)), radius - 2, color, -1, cv2.LINE_AA)
    cv2.ellipse(
        image,
        (x, y + int(9 * scale)),
        (int(33 * scale), int(11 * scale)),
        0,
        0,
        360,
        color,
        -1,
        cv2.LINE_AA,
    )


def _stars(image: np.ndarray) -> None:
    for x, y in _STARS:
        cv2.circle(image, (x, y), 2, (245, 245, 245), -1, cv2.LINE_AA)


def _coelho() -> np.ndarray:
    image = _sky((235, 206, 135), (252, 244, 228))
    cv2.circle(image, (270, 48), 25, (60, 210, 250), -1, cv2.LINE_AA)
    _cloud(image, 58, 58, 1.0)
    _cloud(image, 232, 102, 0.8)
    cv2.rectangle(image, (0, 238), (SIZE, SIZE), (110, 205, 70), -1)
    for x in (32, 284):
        cv2.rectangle(image, (x - 6, 218), (x + 6, 258), (70, 110, 150), -1)
        cv2.circle(image, (x, 206), 26, (80, 170, 60), -1, cv2.LINE_AA)
        cv2.circle(image, (x - 18, 218), 17, (80, 170, 60), -1, cv2.LINE_AA)
        cv2.circle(image, (x + 18, 218), 17, (80, 170, 60), -1, cv2.LINE_AA)
    body = (242, 244, 250)
    pink = (196, 178, 255)
    cv2.ellipse(image, (160, 258), (58, 45), 0, 0, 360, body, -1, cv2.LINE_AA)
    cv2.ellipse(image, (140, 120), (14, 45), -10, 0, 360, body, -1, cv2.LINE_AA)
    cv2.ellipse(image, (180, 120), (14, 45), 10, 0, 360, body, -1, cv2.LINE_AA)
    cv2.ellipse(image, (140, 124), (6, 30), -10, 0, 360, pink, -1, cv2.LINE_AA)
    cv2.ellipse(image, (180, 124), (6, 30), 10, 0, 360, pink, -1, cv2.LINE_AA)
    cv2.circle(image, (160, 190), 42, body, -1, cv2.LINE_AA)
    cv2.circle(image, (146, 186), 5, (40, 40, 40), -1, cv2.LINE_AA)
    cv2.circle(image, (174, 186), 5, (40, 40, 40), -1, cv2.LINE_AA)
    cv2.circle(image, (147, 184), 2, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(image, (175, 184), 2, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.ellipse(image, (160, 199), (7, 5), 0, 0, 360, pink, -1, cv2.LINE_AA)
    cv2.line(image, (160, 204), (160, 210), (90, 90, 90), 2, cv2.LINE_AA)
    cv2.line(image, (160, 210), (152, 214), (90, 90, 90), 2, cv2.LINE_AA)
    cv2.line(image, (160, 210), (168, 214), (90, 90, 90), 2, cv2.LINE_AA)
    cv2.circle(image, (132, 198), 7, (175, 150, 250), -1, cv2.LINE_AA)
    cv2.circle(image, (188, 198), 7, (175, 150, 250), -1, cv2.LINE_AA)
    cv2.ellipse(image, (128, 286), (20, 12), 0, 0, 360, body, -1, cv2.LINE_AA)
    cv2.ellipse(image, (192, 286), (20, 12), 0, 0, 360, body, -1, cv2.LINE_AA)
    for x in range(20, SIZE, 38):
        cv2.line(image, (x, 316), (x + 5, 300), (60, 140, 45), 2, cv2.LINE_AA)
    return image


def _foguete() -> np.ndarray:
    image = _sky((42, 23, 15), (78, 28, 34))
    _stars(image)
    cv2.circle(image, (256, 78), 31, (60, 140, 250), -1, cv2.LINE_AA)
    cv2.ellipse(image, (256, 78), (52, 16), 18, 0, 360, (190, 180, 150), 3, cv2.LINE_AA)
    cv2.circle(image, (246, 68), 7, (110, 175, 255), -1, cv2.LINE_AA)
    body = (242, 242, 242)
    red = (60, 60, 230)
    cv2.rectangle(image, (133, 115), (187, 238), body, -1)
    cv2.ellipse(image, (160, 115), (27, 27), 0, 180, 360, body, -1, cv2.LINE_AA)
    cv2.fillPoly(
        image,
        [np.array([[160, 54], [130, 118], [190, 118]], dtype=np.int32)],
        red,
        cv2.LINE_AA,
    )
    cv2.fillPoly(
        image,
        [np.array([[133, 190], [100, 246], [133, 240]], dtype=np.int32)],
        red,
        cv2.LINE_AA,
    )
    cv2.fillPoly(
        image,
        [np.array([[187, 190], [220, 246], [187, 240]], dtype=np.int32)],
        red,
        cv2.LINE_AA,
    )
    cv2.circle(image, (160, 165), 21, (190, 120, 40), -1, cv2.LINE_AA)
    cv2.circle(image, (160, 165), 16, (250, 220, 150), -1, cv2.LINE_AA)
    cv2.circle(image, (154, 158), 5, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.fillPoly(
        image,
        [np.array([[160, 294], [138, 238], [182, 238]], dtype=np.int32)],
        (0, 130, 255),
        cv2.LINE_AA,
    )
    cv2.fillPoly(
        image,
        [np.array([[160, 278], [150, 240], [170, 240]], dtype=np.int32)],
        (0, 220, 255),
        cv2.LINE_AA,
    )
    return image


def _castelo() -> np.ndarray:
    image = _sky((250, 220, 175), (255, 246, 228))
    _cloud(image, 48, 80, 0.9)
    _cloud(image, 270, 120, 0.8)
    stone = (232, 224, 214)
    shade = (206, 196, 186)
    red = (70, 70, 200)
    blue = (200, 125, 60)
    for x, width, top in ((84, 42, 150), (194, 42, 150), (138, 44, 112)):
        cv2.rectangle(image, (x, top), (x + width, 286), stone, -1)
        cv2.rectangle(image, (x + width - 7, top), (x + width, 286), shade, -1)
        roof = np.array(
            [[x - 6, top], [x + width + 6, top], [x + width // 2, top - 58]], dtype=np.int32
        )
        cv2.fillPoly(image, [roof], red, cv2.LINE_AA)
        cv2.line(image, (x + width // 2, top - 58), (x + width // 2, top - 84), (80, 70, 60), 3)
        flag = np.array(
            [
                [x + width // 2, top - 84],
                [x + width // 2 + 24, top - 76],
                [x + width // 2, top - 66],
            ],
            dtype=np.int32,
        )
        cv2.fillPoly(image, [flag], blue, cv2.LINE_AA)
    cv2.rectangle(image, (110, 196), (210, 286), stone, -1)
    cv2.rectangle(image, (110, 196), (210, 206), shade, -1)
    for x in range(112, 206, 20):
        cv2.rectangle(image, (x, 186), (x + 12, 200), stone, -1)
    cv2.rectangle(image, (144, 242), (176, 286), (80, 60, 50), -1)
    cv2.ellipse(image, (160, 242), (16, 14), 0, 180, 360, (80, 60, 50), -1, cv2.LINE_AA)
    for x, y in ((122, 230), (190, 230), (150, 170), (170, 170)):
        cv2.rectangle(image, (x, y), (x + 10, y + 16), (90, 210, 250), -1)
        cv2.rectangle(image, (x + 5, y), (x + 10, y + 16), (60, 170, 220), -1)
    for x in range(0, SIZE, 34):
        cv2.ellipse(image, (x, 286), (30, 18), 0, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.ellipse(image, (x + 14, 298), (28, 16), 0, 0, 360, (245, 248, 255), -1, cv2.LINE_AA)
    return image


def _gato() -> np.ndarray:
    image = _sky((42, 23, 15), (76, 32, 40))
    _stars(image)
    cv2.circle(image, (250, 252), 44, (200, 215, 232), -1, cv2.LINE_AA)
    for x, y, r in ((234, 238, 8), (262, 268, 6), (272, 236, 4), (240, 276, 5)):
        cv2.circle(image, (x, y), r, (178, 192, 210), -1, cv2.LINE_AA)
    suit = (245, 246, 250)
    orange = (40, 150, 245)
    pink = (190, 170, 255)
    cv2.ellipse(image, (160, 280), (52, 58), 0, 0, 360, suit, -1, cv2.LINE_AA)
    head = (160, 168)
    cv2.circle(image, head, 46, orange, -1, cv2.LINE_AA)
    left_ear = np.array([[118, 146], [126, 104], [150, 132]], dtype=np.int32)
    right_ear = np.array([[202, 146], [194, 104], [170, 132]], dtype=np.int32)
    cv2.fillPoly(image, [left_ear], orange, cv2.LINE_AA)
    cv2.fillPoly(image, [right_ear], orange, cv2.LINE_AA)
    cv2.fillPoly(
        image,
        [np.array([[126, 134], [130, 116], [142, 132]], dtype=np.int32)],
        pink,
        cv2.LINE_AA,
    )
    cv2.fillPoly(
        image,
        [np.array([[194, 134], [190, 116], [178, 132]], dtype=np.int32)],
        pink,
        cv2.LINE_AA,
    )
    cv2.ellipse(image, (145, 164), (5, 7), 0, 0, 360, (35, 35, 45), -1, cv2.LINE_AA)
    cv2.ellipse(image, (175, 164), (5, 7), 0, 0, 360, (35, 35, 45), -1, cv2.LINE_AA)
    cv2.circle(image, (146, 162), 2, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(image, (176, 162), 2, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.ellipse(image, (160, 180), (6, 4), 0, 0, 360, pink, -1, cv2.LINE_AA)
    cv2.line(image, (160, 184), (160, 190), (90, 70, 60), 2, cv2.LINE_AA)
    cv2.line(image, (160, 190), (152, 194), (90, 70, 60), 2, cv2.LINE_AA)
    cv2.line(image, (160, 190), (168, 194), (90, 70, 60), 2, cv2.LINE_AA)
    for dy in (-4, 6):
        cv2.line(image, (132, 184 + dy), (110, 180 + dy), (90, 70, 60), 1, cv2.LINE_AA)
        cv2.line(image, (188, 184 + dy), (210, 180 + dy), (90, 70, 60), 1, cv2.LINE_AA)
    cv2.circle(image, head, 64, (235, 240, 252), 4, cv2.LINE_AA)
    cv2.ellipse(image, (160, 225), (46, 18), 0, 0, 360, (210, 220, 238), -1, cv2.LINE_AA)
    cv2.rectangle(image, (142, 240), (178, 272), (60, 110, 225), -1)
    cv2.circle(image, (152, 250), 4, (90, 220, 250), -1, cv2.LINE_AA)
    cv2.circle(image, (168, 250), 4, (90, 220, 250), -1, cv2.LINE_AA)
    cv2.rectangle(image, (150, 260), (170, 266), (190, 210, 245), -1)
    return image
