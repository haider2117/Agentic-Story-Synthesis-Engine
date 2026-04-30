from __future__ import annotations

from typing import Callable

from memory.chroma_store import commit_to_memory, query_memory
from tools.image_tools import generate_character_image
from tools.llm_tools import extract_characters, generate_script_segment, validate_script_structure
from tools.phase2_tools import (
    face_swapper,
    get_task_graph,
    identity_validator,
    lip_sync_aligner,
    query_stock_footage,
    voice_cloning_synthesizer,
    write_task_graph_log,
)


class ToolNotFoundError(KeyError):
    pass


class MCPRegistry:
    def __init__(self) -> None:
        self._registry: dict[str, Callable] = {}

    def register(self, tool_name: str, fn: Callable) -> None:
        self._registry[tool_name] = fn

    def discover(self, tool_name: str) -> Callable:
        try:
            return self._registry[tool_name]
        except KeyError as exc:
            raise ToolNotFoundError(f"Tool '{tool_name}' was not found in the registry.") from exc

    def list_tools(self) -> list[str]:
        return sorted(self._registry.keys())


registry = MCPRegistry()
registry.register("generate_script_segment", generate_script_segment)
registry.register("validate_script_structure", validate_script_structure)
registry.register("extract_characters", extract_characters)
registry.register("commit_memory", commit_to_memory)
registry.register("query_memory", query_memory)
registry.register("generate_character_image", generate_character_image)
registry.register("get_task_graph", get_task_graph)
registry.register("voice_cloning_synthesizer", voice_cloning_synthesizer)
registry.register("query_stock_footage", query_stock_footage)
registry.register("face_swapper", face_swapper)
registry.register("identity_validator", identity_validator)
registry.register("lip_sync_aligner", lip_sync_aligner)
registry.register("write_task_graph_log", write_task_graph_log)


def discover_tool(name: str) -> Callable:
    return registry.discover(name)
