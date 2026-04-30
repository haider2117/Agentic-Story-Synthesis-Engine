from __future__ import annotations

from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def voice_synth_node(state: WriterRoomState) -> dict[str, Any]:
    print("[voice_synth] Generating scene audio tracks...")
    voice_cloning_synthesizer = discover_tool("voice_cloning_synthesizer")
    commit_memory = discover_tool("commit_memory")

    audio_tracks: list[str] = []
    logs: list[dict[str, Any]] = list(state.get("phase2_logs", []))
    for task in state.get("scene_tasks", []):
        result = voice_cloning_synthesizer(task)
        path = str(result.get("path", ""))
        if path:
            audio_tracks.append(path)
        logs.append({"stage": "voice_synth", "scene_id": task.get("scene_id"), **result})
        commit_memory("phase2", f"{task.get('scene_id')}_audio", str(result), {"stage": "voice_synth"})

    return {"audio_tracks": audio_tracks, "phase2_logs": logs, "status": "audio_generated"}
