from __future__ import annotations

import json
import re
from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def _decompose_story_beats(raw_prompt: str, target_count: int = 3) -> list[str]:
    chunks = [part.strip() for part in re.split(r"[.!?\n]+", raw_prompt) if part.strip()]
    beats = chunks[:target_count]
    while len(beats) < target_count:
        beats.append(f"Escalate conflict beat {len(beats) + 1}")
    return beats


def _attach_visual_context(script: dict[str, Any]) -> dict[str, Any]:
    for scene in script.get("scenes", []):
        location = scene.get("location", "unknown location")
        mood = scene.get("mood", "dramatic")
        scene["visual_context"] = f"Wide establishing shot of {location} with a {mood.lower()} tone."

        for dialogue_item in scene.get("dialogue", []):
            if not dialogue_item.get("visual_cue"):
                speaker = dialogue_item.get("speaker", "Character")
                dialogue_item["visual_cue"] = f"Close-up on {speaker}, cinematic rim lighting."
    return script


def scriptwriter_node(state: WriterRoomState) -> dict[str, Any]:
    print("[scriptwriter] Interpreting prompt...")
    raw_prompt = state.get("raw_input", "").strip()

    print("[scriptwriter] Decomposing prompt into narrative beats...")
    beats = _decompose_story_beats(raw_prompt, target_count=3)
    beat_text = "\n".join(f"- Beat {index}: {beat}" for index, beat in enumerate(beats, start=1))

    print("[scriptwriter] Generating script segment from decomposed beats...")
    generation_prompt = (
        f"Primary story intent:\n{raw_prompt}\n\n"
        f"Narrative beat plan:\n{beat_text}\n\n"
        "Generate scenes that map directly to these beats and include cinematic dialogue visual cues."
    )

    generate_script_segment = discover_tool("generate_script_segment")
    result = generate_script_segment(generation_prompt, num_scenes=3)
    result = _attach_visual_context(result)

    commit_memory = discover_tool("commit_memory")
    commit_memory(
        "scripts",
        "script_001",
        json.dumps(result, ensure_ascii=True, indent=2),
        {
            "source": "scriptwriter",
            "title": result.get("title", ""),
            "beat_1": beats[0],
            "beat_2": beats[1],
            "beat_3": beats[2],
        },
    )

    print("[scriptwriter] Script generated and committed to memory.")
    return {"script": result, "status": "script_generated"}
