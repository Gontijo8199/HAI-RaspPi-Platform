"""
Gera trajetórias reais de difusão num PC com GPU, prontas para copiar para
models/diffusion_trajectories/ (o Raspberry Pi só lê os JPEGs).

Requer diffusers, torch e Pillow, que não entram no requirements.txt do Pi.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

MODEL = "runwayml/stable-diffusion-v1-5"
PROMPTS = [
    {
        "id": "coelho",
        "title": "Coelho na floresta",
        "prompt": "um coelho fofo na floresta, com orelhas longas, grama e céu azul",
        "english": "a cute fluffy rabbit in a sunny forest, long ears, green grass, blue sky",
    },
    {
        "id": "foguete",
        "title": "Foguete no espaço",
        "prompt": "um foguete colorido no espaço, com estrelas e um planeta",
        "english": "a colorful rocket in space, stars and a planet",
    },
    {
        "id": "castelo",
        "title": "Castelo nas nuvens",
        "prompt": "um castelo nas nuvens, com torres altas e bandeiras",
        "english": "a castle in the clouds, tall towers and flags",
    },
    {
        "id": "gato",
        "title": "Gato astronauta",
        "prompt": "um gatinho astronauta com capacete espacial flutuando na lua",
        "english": "an astronaut cat with a space helmet floating on the moon",
    },
]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera trajetórias reais de difusão passo a passo para o módulo Difusão."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "models" / "diffusion_trajectories",
        help="pasta de saída com manifest.json e uma pasta por cena",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=12,
        help="quantidade de passos de difusão salvos (padrão: 12)",
    )
    args = parser.parse_args()
    if args.steps < 2:
        parser.error("--steps precisa ser pelo menos 2.")

    try:
        import torch
        from diffusers import AutoPipelineForText2Image, DDIMScheduler
        from PIL import Image
    except ImportError:
        raise SystemExit(
            "Instale as dependências num PC forte: pip install diffusers torch accelerate pillow"
        )

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    pipe = AutoPipelineForText2Image.from_pretrained(
        MODEL, torch_dtype=dtype, safety_checker=None, requires_safety_checker=False
    )
    pipe.scheduler = DDIMScheduler.from_config(pipe.scheduler.config)
    pipe = pipe.to(device)
    pipe.set_progress_bar_config(disable=True)

    args.output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for item in PROMPTS:
        folder = args.output / item["id"]
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("step_*"):
            if old.is_file():
                old.unlink()

        def save_step(pipeline, step_index, timestep, callback_kwargs):
            latents = callback_kwargs["latents"]
            image = pipeline.vae.decode(
                latents / pipeline.vae.config.scaling_factor, return_dict=False
            )[0]
            image = (image / 2 + 0.5).clamp(0, 1)
            array = (image[0].permute(1, 2, 0).float().cpu().numpy() * 255).round().astype("uint8")
            Image.fromarray(array).save(folder / f"step_{step_index:02d}.jpg", quality=92)
            return callback_kwargs

        print(f"Gerando {item['id']} ({item['title']})…")
        pipe(
            item["english"],
            num_inference_steps=args.steps,
            guidance_scale=7.5,
            generator=torch.Generator(device=device).manual_seed(7),
            callback_on_step_end=save_step,
            callback_on_step_end_tensor_inputs=["latents"],
        )
        manifest.append({"id": item["id"], "title": item["title"], "prompt": item["prompt"]})

    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Pronto: {len(manifest)} trajetórias em {args.output}")


if __name__ == "__main__":
    main()
