from __future__ import annotations

import json
from typing import Any

from state import WriterRoomState


def _print_separator() -> None:
    print("=" * 72)


def hitl_node(state: WriterRoomState) -> dict[str, Any]:
    _print_separator()
    print("=== HUMAN-IN-THE-LOOP REVIEW ===")

    script = state.get("script", {})
    print(f"Title: {script.get('title', 'Untitled')}")
    print(f"Genre: {script.get('genre', 'Unknown')}")
    print("Scenes:")

    for scene in script.get("scenes", []):
        dialogue = scene.get("dialogue", [])
        first_line = dialogue[0].get("line", "") if dialogue else ""
        characters = ", ".join(scene.get("characters", [])) if scene.get("characters") else "None"
        print(f"- Scene {scene.get('scene_id', '?')} | {scene.get('location', 'Unknown location')}")
        print(f"  Characters: {characters}")
        print(f"  First dialogue line: {first_line}")

    print("Characters found so far:")
    for character in state.get("characters", []):
        print(json.dumps(character, ensure_ascii=True, indent=2))

    approval = input("Approve this script? (yes/no): ").strip().lower()
    if approval == "yes":
        print("[hitl] Script approved by human reviewer.")
        return {"hitl_approved": True, "status": "approved"}

    revised_prompt = input("Enter revised prompt or feedback: ")
    print("[hitl] Script rejected. Capturing revised prompt.")
    return {"hitl_approved": False, "status": "rejected", "raw_input": revised_prompt}
