from __future__ import annotations

import base64
import os
import re
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageStat

PROJECT_ROOT = Path(__file__).resolve().parent.parent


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


def generate_character_image(character: dict, output_dir: str = "./outputs/images") -> str:
    output_path = _resolve_output_dir(output_dir)
    character_name = _sanitize_filename(str(character.get("name", "character")))
    image_path = output_path / f"{character_name}.png"

    appearance = str(character.get("appearance", "Detailed cinematic portrait"))
    reference_style = str(character.get("reference_style", "cinematic, realistic"))
    prompt = f"{appearance}, {reference_style}, highly detailed, cinematic portrait, professional lighting, 8k"
    payload = {
        "prompt": prompt,
        "negative_prompt": "blurry, low quality, distorted",
        "steps": 20,
        "width": 512,
        "height": 512,
        "cfg_scale": 7,
    }

    sd_api_url = os.getenv("SD_API_URL", "http://127.0.0.1:7860").rstrip("/")
    endpoint = f"{sd_api_url}/sdapi/v1/txt2img"

    try:
        print(f"[image_tools] Requesting SD image for {character_name}...")
        response = requests.post(endpoint, json=payload, timeout=120)
        response.raise_for_status()
        response_json: dict[str, Any] = response.json()
        images = response_json.get("images", [])
        if not images:
            raise RuntimeError("Stable Diffusion response did not include any images.")

        encoded_image = images[0]
        if "," in encoded_image:
            encoded_image = encoded_image.split(",", 1)[1]
        image_bytes = base64.b64decode(encoded_image)
        image_path.write_bytes(image_bytes)

        if _is_mostly_black(image_path):
            print(
                f"[image_tools] SD returned a near-black image for {character_name}. "
                "Replacing with readable placeholder."
            )
            _create_placeholder_image(image_path, character_name)
        else:
            print(f"[image_tools] SD image generation succeeded for {character_name}.")
    except Exception as exc:
        print(
            f"[image_tools] SD generation failed for {character_name}. "
            f"Using placeholder image. Reason: {exc}"
        )
        _create_placeholder_image(image_path, character_name)

    return str(image_path)
