from __future__ import annotations

from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def image_synthesizer_node(state: WriterRoomState) -> dict[str, Any]:
    print("[image_synthesizer] Generating character images...")
    generate_character_image = discover_tool("generate_character_image")
    image_paths: list[str] = []

    for character in state.get("characters", []):
        image_path = generate_character_image(character)
        image_paths.append(image_path)
        print(f"[image_synthesizer] Created image: {image_path}")

    return {"images": image_paths, "status": "images_generated"}
