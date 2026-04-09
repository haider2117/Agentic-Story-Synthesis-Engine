from __future__ import annotations

import json
import re
from typing import Any

from mcp_registry import discover_tool
from state import WriterRoomState


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def _parse_memory_character(content: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(content)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


def _merge_character_profile(current: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, Any]:
    if not previous:
        return current

    merged = dict(previous)
    merged.update({key: value for key, value in current.items() if value not in (None, "", [], {})})

    if not merged.get("appearance"):
        merged["appearance"] = previous.get("appearance") or current.get("appearance") or "Cinematic portrait"
    if not merged.get("reference_style"):
        merged["reference_style"] = current.get("reference_style") or previous.get("reference_style") or "cinematic, realistic"
    if not isinstance(merged.get("personality_traits"), list):
        merged["personality_traits"] = current.get("personality_traits") or previous.get("personality_traits") or []

    return merged


def _resolve_scene_character_name(name: str, canonical_by_norm: dict[str, str]) -> str:
    normalized = _normalize_name(name)
    if normalized in canonical_by_norm:
        return canonical_by_norm[normalized]

    fuzzy_matches = [
        canonical_name
        for candidate_norm, canonical_name in canonical_by_norm.items()
        if normalized and (normalized in candidate_norm or candidate_norm in normalized)
    ]
    if fuzzy_matches:
        return max(fuzzy_matches, key=len)
    return name


def character_designer_node(state: WriterRoomState) -> dict[str, Any]:
    print("[character_designer] Extracting character metadata...")
    extract_characters = discover_tool("extract_characters")
    extracted_characters = extract_characters(state["script"])

    query_memory = discover_tool("query_memory")

    canonical_characters: list[dict[str, Any]] = []
    canonical_by_norm: dict[str, str] = {}

    for character in extracted_characters:
        current_name = str(character.get("name", "unknown_character")).strip() or "unknown_character"
        memory_hits = query_memory("characters", current_name, n_results=3)

        previous_profile: dict[str, Any] | None = None
        for hit in memory_hits:
            content = str(hit.get("content", ""))
            candidate = _parse_memory_character(content)
            if candidate:
                previous_profile = candidate
                break

        merged = _merge_character_profile(character, previous_profile)
        merged_name = str(merged.get("name", current_name)).strip() or current_name
        merged["name"] = merged_name
        canonical_characters.append(merged)
        canonical_by_norm[_normalize_name(current_name)] = merged_name
        canonical_by_norm[_normalize_name(merged_name)] = merged_name

    normalized_script = dict(state.get("script", {}))
    normalized_scenes: list[dict[str, Any]] = []
    for scene in normalized_script.get("scenes", []):
        scene_copy = dict(scene)
        normalized_names: list[str] = []
        for name in scene_copy.get("characters", []):
            resolved = _resolve_scene_character_name(str(name), canonical_by_norm)
            if resolved not in normalized_names:
                normalized_names.append(resolved)
        scene_copy["characters"] = normalized_names
        normalized_scenes.append(scene_copy)
    normalized_script["scenes"] = normalized_scenes

    commit_memory = discover_tool("commit_memory")
    for character in canonical_characters:
        character_name = str(character.get("name", "unknown_character"))
        safe_doc_id = re.sub(r"[^A-Za-z0-9_-]+", "_", character_name).strip("_") or "character"
        commit_memory(
            "characters",
            safe_doc_id,
            json.dumps(character, ensure_ascii=True, indent=2),
            {
                "role": character.get("role", "supporting"),
                "reference_style": character.get("reference_style", "cinematic, realistic"),
            },
        )

    print(f"[character_designer] Designed {len(canonical_characters)} characters with identity reconciliation.")
    return {
        "characters": canonical_characters,
        "script": normalized_script,
        "status": "characters_designed",
    }
