from __future__ import annotations

import os
from pathlib import Path

import requests
from dotenv import load_dotenv

from graph import app
from state import WriterRoomState

PROJECT_ROOT = Path(__file__).resolve().parent


def _read_text_or_literal(raw: str) -> str:
    candidate = Path(raw).expanduser()
    if raw.lower().endswith(".txt") and candidate.exists():
        return candidate.read_text(encoding="utf-8")
    return raw


def _build_state(input_mode: str, raw_input: str) -> WriterRoomState:
    return {
        "input_mode": input_mode,
        "raw_input": raw_input,
        "script": {},
        "characters": [],
        "images": [],
        "validation_errors": [],
        "hitl_approved": False,
        "status": "processing",
        "memory_committed": False,
    }


def _preflight_checks() -> None:
    groq_key = os.getenv("GROQ_API_KEY", "")
    groq_ready = bool(groq_key and groq_key != "your_groq_api_key_here")
    print(f"[preflight] GROQ_API_KEY configured: {'yes' if groq_ready else 'no'}")

    sd_api_url = os.getenv("SD_API_URL", "http://127.0.0.1:7860").rstrip("/")
    try:
        response = requests.get(f"{sd_api_url}/sdapi/v1/options", timeout=5)
        if response.ok:
            print(f"[preflight] Stable Diffusion API reachable at {sd_api_url}")
        else:
            print(
                f"[preflight] Stable Diffusion API reachable but returned status {response.status_code}. "
                "Placeholder images may be used."
            )
    except Exception:
        print(f"[preflight] Stable Diffusion API not reachable at {sd_api_url}. Placeholder images will be used.")


def main() -> None:
    load_dotenv(str(PROJECT_ROOT / ".env"))

    print("=" * 72)
    print("The Writer's Room - Phase 1 of PROJECT MONTAGE")
    print("=" * 72)
    _preflight_checks()

    mode = input("Select mode - (1) Manual script  (2) Auto generate: ").strip()

    if mode == "1":
        raw = input("Paste your script here (or filename to read): ").strip()
        raw_input = _read_text_or_literal(raw)
        initial_state = _build_state("manual", raw_input)
    else:
        prompt = input("Enter your story prompt: ").strip()
        initial_state = _build_state("auto", prompt)

    final_state = app.invoke(initial_state)

    scene_count = len(final_state.get("script", {}).get("scenes", []))
    character_count = len(final_state.get("characters", []))
    image_paths = final_state.get("images", [])

    print("=" * 72)
    print(f"Status: {final_state.get('status', 'unknown')}")
    print(f"Number of scenes generated: {scene_count}")
    print(f"Number of characters: {character_count}")
    print(f"Image paths: {image_paths}")
    if final_state.get("validation_errors"):
        print(f"Validation errors: {final_state.get('validation_errors')}")
    print("Outputs saved to outputs/ folder")


if __name__ == "__main__":
    main()
