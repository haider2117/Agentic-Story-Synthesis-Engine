from operator import add
from typing import Annotated, Any, TypedDict


class WriterRoomState(TypedDict):
    input_mode: str
    raw_input: str
    script: dict[str, Any]
    characters: list[dict[str, Any]]
    images: list[str]
    validation_errors: list[str]
    hitl_approved: bool
    status: str
    memory_committed: bool
    scene_tasks: list[dict[str, Any]]
    task_graph: dict[str, Any]
    audio_tracks: list[str]
    raw_scenes: list[str]
    frame_sequences: list[str]
    lipsynced_scenes: list[str]
    phase2_logs: Annotated[list[dict[str, Any]], add]
