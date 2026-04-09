from __future__ import annotations

import json
from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def validator_node(state: WriterRoomState) -> dict[str, Any]:
    print("[validator] Checking manual script input...")
    if state["input_mode"] == "auto":
        print("[validator] Auto mode detected. Skipping validation.")
        return {"validation_errors": [], "status": "validated"}

    validate_script_structure = discover_tool("validate_script_structure")
    validation_result = validate_script_structure(state["raw_input"])

    if not validation_result.get("valid", False):
        print("[validator] Validation failed.")
        errors = list(validation_result.get("errors", []))
        suggestions = list(validation_result.get("suggestions", []))
        for suggestion in suggestions:
            errors.append(f"Suggestion: {suggestion}")
        return {
            "validation_errors": errors,
            "status": "rejected",
        }

    print("[validator] Validation passed. Converting raw text into standard script JSON...")
    parsed_script: dict[str, Any] | None = None
    try:
        candidate = json.loads(state["raw_input"])
        if isinstance(candidate, dict) and isinstance(candidate.get("scenes"), list):
            parsed_script = candidate
            print("[validator] Manual input already in structured JSON format.")
    except Exception:
        parsed_script = None

    if parsed_script is None:
        generate_script_segment = discover_tool("generate_script_segment")
        parsed_script = generate_script_segment(state["raw_input"], num_scenes=3)

    return {
        "script": parsed_script,
        "validation_errors": [],
        "status": "validated",
    }
