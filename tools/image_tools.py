from __future__ import annotations

import os
import re
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from huggingface_hub import InferenceClient
from PIL import Image, ImageDraw, ImageStat

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _hf_token() -> str | None:
    token = (os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACEHUB_API_TOKEN") or "").strip()
    return token or None


def _hf_model() -> str:
    return os.getenv("HF_IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell").strip()


def _hf_provider() -> str:
    return os.getenv("HF_PROVIDER", "hf-inference").strip()


def _resolve_output_dir(output_dir: str) -> Path:
    path = Path(output_dir)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def _sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")
    return cleaned or "character"


def _create_placeholder_image(path: Path, character_name: str) -> None:
    image = Image.new("RGB", (512, 512), color=(180, 180, 180))
    draw = ImageDraw.Draw(image)
    draw.rectangle([(40, 40), (472, 472)], outline=(120, 120, 120), width=4)
    label = f"Placeholder\n{character_name}"
    draw.multiline_text((60, 220), label, fill=(50, 50, 50), spacing=10)
    image.save(path, format="PNG")


def _is_mostly_black(image_path: Path, threshold: float = 8.0) -> bool:
    with Image.open(image_path) as image:
        grayscale = image.convert("L")
        mean_brightness = ImageStat.Stat(grayscale).mean[0]
    return mean_brightness < threshold


def _generate_image_bytes_huggingface(
    prompt: str,
    negative_prompt: str,
    width: int,
    height: int,
    steps: int,
    cfg_scale: float,
) -> bytes:
    token = _hf_token()
    if not token:
        raise RuntimeError(
            "Set HF_TOKEN (create one at https://huggingface.co/settings/tokens)."
        )

    model = _hf_model()
    client = InferenceClient(api_key=token, provider=_hf_provider())
    image = client.text_to_image(
        prompt=prompt,
        model=model,
        negative_prompt=negative_prompt,
        width=width,
        height=height,
        num_inference_steps=min(max(steps, 1), 30),
        guidance_scale=cfg_scale,
    )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _save_image_bytes_as_png(image_bytes: bytes, image_path: Path) -> None:
    with Image.open(BytesIO(image_bytes)) as img:
        img.convert("RGB").save(image_path, format="PNG")


def generate_character_image(character: dict, output_dir: str = "./outputs/images") -> str:
    output_path = _resolve_output_dir(output_dir)
    character_name = _sanitize_filename(str(character.get("name", "character")))
    image_path = output_path / f"{character_name}.png"

    appearance = str(character.get("appearance", "Detailed cinematic portrait"))
    reference_style = str(character.get("reference_style", "cinematic, realistic"))
    prompt = f"{appearance}, {reference_style}, highly detailed, cinematic portrait, professional lighting, 8k"
    negative = "blurry, low quality, distorted"

    width, height, steps, cfg = 512, 512, 20, 7.0

    try:
        print(f"[image_tools] Requesting Hugging Face image for {character_name}...")
        image_bytes = _generate_image_bytes_huggingface(
            prompt, negative, width, height, steps, cfg
        )
        _save_image_bytes_as_png(image_bytes, image_path)

        if _is_mostly_black(image_path):
            print(
                f"[image_tools] HF returned a near-black image for {character_name}. "
                "Replacing with readable placeholder."
            )
            _create_placeholder_image(image_path, character_name)
        else:
            print(f"[image_tools] Image generation succeeded for {character_name}.")
    except Exception as exc:
        print(
            f"[image_tools] Hugging Face generation failed for {character_name}. "
            f"Using placeholder image. Reason: {exc}"
        )
        _create_placeholder_image(image_path, character_name)

    return str(image_path)
