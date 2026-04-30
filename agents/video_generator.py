from __future__ import annotations

from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def video_gen_node(state: WriterRoomState) -> dict[str, Any]:
    print("[video_gen] Retrieving scene footage...")
    query_stock_footage = discover_tool("query_stock_footage")
    commit_memory = discover_tool("commit_memory")

    raw_scenes: list[str] = []
    frame_sequences: list[str] = []
    logs: list[dict[str, Any]] = list(state.get("phase2_logs", []))
    for task in state.get("scene_tasks", []):
        result = query_stock_footage(task)
        path = str(result.get("path", ""))
        if path:
            raw_scenes.append(path)
        frame_sequences.append("")  # reserved for future extracted frame directories
        logs.append({"stage": "video_gen", "scene_id": task.get("scene_id"), **result})
        commit_memory("phase2", f"{task.get('scene_id')}_video", str(result), {"stage": "video_gen"})

    return {
        "raw_scenes": raw_scenes,
        "frame_sequences": frame_sequences,
        "phase2_logs": logs,
        "status": "video_generated",
    }
