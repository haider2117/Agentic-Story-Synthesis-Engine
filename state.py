from typing import Any, TypedDict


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
