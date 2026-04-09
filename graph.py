from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langgraph.graph import END, StateGraph

from agents.character_designer import character_designer_node
from agents.hitl import hitl_node
from agents.image_synthesizer import image_synthesizer_node
from agents.scriptwriter import scriptwriter_node
from agents.validator import validator_node
from state import WriterRoomState

PROJECT_ROOT = Path(__file__).resolve().parent


def mode_selector_node(state: WriterRoomState) -> dict[str, Any]:
    print(f"Mode selected: {state['input_mode']}")
    return state


def memory_commit_node(state: WriterRoomState) -> dict[str, Any]:
    outputs_dir = PROJECT_ROOT / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    scene_manifest_path = outputs_dir / "scene_manifest.json"
    character_db_path = outputs_dir / "character_db.json"

    with scene_manifest_path.open("w", encoding="utf-8") as manifest_file:
        json.dump(state.get("script", {}), manifest_file, ensure_ascii=True, indent=2)

    with character_db_path.open("w", encoding="utf-8") as character_file:
        json.dump(state.get("characters", []), character_file, ensure_ascii=True, indent=2)

    print("✓ Outputs saved to outputs/ directory")
    return {"memory_committed": True, "status": "complete"}


def _route_mode(state: WriterRoomState) -> str:
    return state.get("input_mode", "auto")


def _route_validator(state: WriterRoomState) -> str:
    return "rejected" if state.get("status") == "rejected" else "continue"


def _route_hitl(state: WriterRoomState) -> str:
    return "approved" if state.get("hitl_approved") else "rejected"


graph = StateGraph(WriterRoomState)
graph.add_node("mode_selector", mode_selector_node)
graph.add_node("validator", validator_node)
graph.add_node("scriptwriter", scriptwriter_node)
graph.add_node("hitl", hitl_node)
graph.add_node("character_designer", character_designer_node)
graph.add_node("image_synthesizer", image_synthesizer_node)
graph.add_node("memory_commit", memory_commit_node)

graph.set_entry_point("mode_selector")

graph.add_conditional_edges(
    "mode_selector",
    _route_mode,
    {
        "manual": "validator",
        "auto": "scriptwriter",
    },
)
graph.add_conditional_edges(
    "validator",
    _route_validator,
    {
        "rejected": END,
        "continue": "hitl",
    },
)
graph.add_edge("scriptwriter", "hitl")
graph.add_conditional_edges(
    "hitl",
    _route_hitl,
    {
        "approved": "character_designer",
        "rejected": "scriptwriter",
    },
)
graph.add_edge("character_designer", "image_synthesizer")
graph.add_edge("image_synthesizer", "memory_commit")
graph.add_edge("memory_commit", END)

app = graph.compile()
