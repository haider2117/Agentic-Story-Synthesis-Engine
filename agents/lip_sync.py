from __future__ import annotations

from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def lip_sync_node(state: WriterRoomState) -> dict[str, Any]:
    print("[lip_sync] Aligning audio with scene visuals...")
    lip_sync_aligner = discover_tool("lip_sync_aligner")
    commit_memory = discover_tool("commit_memory")

    synced: list[str] = []
    logs: list[dict[str, Any]] = list(state.get("phase2_logs", []))
    tasks = list(state.get("scene_tasks", []))
    videos = list(state.get("raw_scenes", []))
    audios = list(state.get("audio_tracks", []))

    for idx, task in enumerate(tasks):
        video_path = videos[idx] if idx < len(videos) else ""
        audio_path = audios[idx] if idx < len(audios) else ""
        result = lip_sync_aligner(task, video_path, audio_path)
        synced.append(str(result.get("path", video_path)))
        logs.append({"stage": "lip_sync", "scene_id": task.get("scene_id"), **result})
        commit_memory("phase2", f"{task.get('scene_id')}_lipsync", str(result), {"stage": "lip_sync"})

    return {"lipsynced_scenes": synced, "phase2_logs": logs, "status": "lipsynced"}
