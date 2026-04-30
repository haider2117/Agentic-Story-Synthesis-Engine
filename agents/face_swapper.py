from __future__ import annotations

from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def face_swap_node(state: WriterRoomState) -> dict[str, Any]:
    print("[face_swap] Validating identities and mapping faces...")
    face_swapper = discover_tool("face_swapper")
    commit_memory = discover_tool("commit_memory")

    remapped_scenes: list[str] = []
    logs: list[dict[str, Any]] = list(state.get("phase2_logs", []))
    tasks = list(state.get("scene_tasks", []))
    scene_paths = list(state.get("raw_scenes", []))
    for idx, task in enumerate(tasks):
        in_path = scene_paths[idx] if idx < len(scene_paths) else ""
        result = face_swapper(task, in_path, state.get("characters", []))
        out_path = str(result.get("path", in_path))
        remapped_scenes.append(out_path)
        logs.append({"stage": "face_swap", "scene_id": task.get("scene_id"), **result})
        commit_memory("phase2", f"{task.get('scene_id')}_face", str(result), {"stage": "face_swap"})

    return {"raw_scenes": remapped_scenes, "phase2_logs": logs, "status": "face_swapped"}
