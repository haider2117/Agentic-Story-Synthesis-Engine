from __future__ import annotations

from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def scene_parser_node(state: WriterRoomState) -> dict[str, Any]:
    print("[scene_parser] Building scene task graph...")
    get_task_graph = discover_tool("get_task_graph")
    write_task_graph_log = discover_tool("write_task_graph_log")
    commit_memory = discover_tool("commit_memory")

    task_graph = get_task_graph(state.get("script", {}))
    scene_tasks = list(task_graph.get("tasks", []))
    task_graph_log = write_task_graph_log(task_graph)
    commit_memory(
        "phase2",
        "task_graph_latest",
        str(task_graph),
        {"kind": "task_graph", "scene_count": len(scene_tasks), "log_path": task_graph_log},
    )
    print(f"[scene_parser] Prepared {len(scene_tasks)} scene tasks.")
    return {
        "task_graph": task_graph,
        "scene_tasks": scene_tasks,
        "phase2_logs": [{"stage": "scene_parser", "task_graph_log": task_graph_log}],
        "status": "task_graph_built",
    }
