from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def _strip_json_fences(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_json_candidate(text: str) -> str:
    cleaned = _strip_json_fences(text)
    if cleaned.startswith("{") and cleaned.endswith("}"):
        return cleaned
    if cleaned.startswith("[") and cleaned.endswith("]"):
        return cleaned

    object_start = cleaned.find("{")
    object_end = cleaned.rfind("}")
    if object_start != -1 and object_end != -1 and object_end > object_start:
        return cleaned[object_start : object_end + 1]

    array_start = cleaned.find("[")
    array_end = cleaned.rfind("]")
    if array_start != -1 and array_end != -1 and array_end > array_start:
        return cleaned[array_start : array_end + 1]

    return cleaned


def _parse_json_response(text: str) -> Any:
    candidate = _extract_json_candidate(text)
    return json.loads(candidate)


def _get_llm() -> ChatGroq | None:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        return None
    return ChatGroq(model=MODEL_NAME, temperature=0.2, groq_api_key=api_key)


def _call_llm(system_prompt: str, user_prompt: str, max_retries: int = 2) -> str:
    llm = _get_llm()
    if llm is None:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
            return getattr(response, "content", str(response))
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                print(f"[llm] Groq call attempt {attempt} failed. Retrying...")
                time.sleep(0.6)

    raise RuntimeError(f"Groq call failed after {max_retries} attempts: {last_error}")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", " ", text).strip()
    slug = re.sub(r"\s+", " ", slug)
    if not slug:
        return "Untitled Story"
    words = slug.split()
    return " ".join(words[:8]).title()


def _fallback_script(prompt: str, num_scenes: int) -> dict[str, Any]:
    title = _slugify(prompt) if prompt else "Untitled Story"
    genre = "Drama"
    prompt_words = [word for word in re.findall(r"[A-Za-z0-9']+", prompt) if len(word) > 2]
    lead_one = prompt_words[0].title() if prompt_words else "Alex"
    lead_two = prompt_words[1].title() if len(prompt_words) > 1 else "Jordan"
    scenes = []

    for index in range(1, num_scenes + 1):
        scenes.append(
            {
                "scene_id": index,
                "location": f"Scene Location {index}",
                "time_of_day": "Evening" if index % 2 == 0 else "Morning",
                "characters": [lead_one, lead_two] if index == 1 else [lead_one],
                "action_description": f"A fallback scene inspired by: {prompt[:120] or 'an original story idea'}.",
                "dialogue": [
                    {
                        "speaker": lead_one,
                        "line": f"We need to move forward with the plan in scene {index}.",
                        "visual_cue": "Character framed in cinematic lighting.",
                    }
                ],
                "mood": "Tense" if index % 2 == 0 else "Reflective",
            }
        )

    return {"scenes": scenes, "title": title, "genre": genre}


def _normalize_script_structure(script: dict[str, Any], num_scenes: int, prompt: str) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "title": str(script.get("title") or _slugify(prompt)),
        "genre": str(script.get("genre") or "Drama"),
        "scenes": [],
    }

    scenes = script.get("scenes") if isinstance(script.get("scenes"), list) else []
    if not scenes:
        scenes = _fallback_script(prompt, max(1, num_scenes)).get("scenes", [])

    for index, raw_scene in enumerate(scenes, start=1):
        scene = raw_scene if isinstance(raw_scene, dict) else {}
        characters = scene.get("characters") if isinstance(scene.get("characters"), list) else []
        normalized_characters = [str(name).strip() for name in characters if str(name).strip()]
        if not normalized_characters:
            normalized_characters = ["Protagonist"]

        dialogue_items = scene.get("dialogue") if isinstance(scene.get("dialogue"), list) else []
        normalized_dialogue: list[dict[str, str]] = []
        for line_index, raw_line in enumerate(dialogue_items, start=1):
            line_item = raw_line if isinstance(raw_line, dict) else {}
            speaker = str(line_item.get("speaker") or normalized_characters[0]).strip() or normalized_characters[0]
            line_text = str(line_item.get("line") or f"Line {line_index} from {speaker}.").strip()
            visual_cue = str(line_item.get("visual_cue") or f"Close-up on {speaker}, cinematic lighting.").strip()
            normalized_dialogue.append(
                {
                    "speaker": speaker,
                    "line": line_text,
                    "visual_cue": visual_cue,
                }
            )

        if not normalized_dialogue:
            normalized_dialogue.append(
                {
                    "speaker": normalized_characters[0],
                    "line": "We need to keep moving.",
                    "visual_cue": f"Close-up on {normalized_characters[0]}, shallow depth of field.",
                }
            )

        normalized_scene = {
            "scene_id": int(scene.get("scene_id") or index),
            "location": str(scene.get("location") or f"Scene Location {index}"),
            "time_of_day": str(scene.get("time_of_day") or ("Evening" if index % 2 == 0 else "Morning")),
            "characters": normalized_characters,
            "action_description": str(scene.get("action_description") or "Characters advance the core conflict."),
            "dialogue": normalized_dialogue,
            "mood": str(scene.get("mood") or "Dramatic"),
        }
        normalized["scenes"].append(normalized_scene)

    if len(normalized["scenes"]) < max(1, num_scenes):
        fallback_scenes = _fallback_script(prompt, num_scenes).get("scenes", [])
        needed = num_scenes - len(normalized["scenes"])
        normalized["scenes"].extend(fallback_scenes[:needed])
    elif len(normalized["scenes"]) > num_scenes:
        normalized["scenes"] = normalized["scenes"][:num_scenes]

    return normalized


def _fallback_validation(script_text: str) -> dict[str, Any]:
    cleaned = _strip_json_fences(script_text)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "valid": False,
            "errors": ["Script text is not valid JSON or a recognizable structured script."],
            "suggestions": ["Format the script as JSON with title, genre, and scenes."],
        }

    if not isinstance(parsed, dict):
        return {
            "valid": False,
            "errors": ["Script content must be a JSON object."],
            "suggestions": ["Wrap the script in a JSON object with title, genre, and scenes."],
        }

    errors: list[str] = []
    suggestions: list[str] = []
    if "title" not in parsed:
        errors.append("missing title")
        suggestions.append("Add a title field.")
    if "genre" not in parsed:
        errors.append("missing genre")
        suggestions.append("Add a genre field.")
    if not isinstance(parsed.get("scenes"), list):
        errors.append("missing scenes")
        suggestions.append("Add a scenes array.")
    else:
        required_scene_keys = {
            "scene_id",
            "location",
            "time_of_day",
            "characters",
            "action_description",
            "dialogue",
            "mood",
        }
        for index, scene in enumerate(parsed["scenes"], start=1):
            if not isinstance(scene, dict):
                errors.append(f"scene {index} is not an object")
                continue
            missing = sorted(required_scene_keys.difference(scene.keys()))
            for key in missing:
                errors.append(f"scene {index} missing {key}")
            dialogue = scene.get("dialogue")
            if isinstance(dialogue, list):
                for line_index, line_item in enumerate(dialogue, start=1):
                    if not isinstance(line_item, dict):
                        errors.append(f"scene {index} dialogue {line_index} is not an object")
                        continue
                    for field in ("speaker", "line", "visual_cue"):
                        if field not in line_item:
                            errors.append(f"scene {index} dialogue {line_index} missing {field}")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "suggestions": suggestions or ["Ensure every scene contains all required fields and dialogue visual cues."],
    }


def _fallback_characters(script: dict[str, Any]) -> list[dict[str, Any]]:
    discovered: list[str] = []
    seen: set[str] = set()
    for scene in script.get("scenes", []):
        for name in scene.get("characters", []):
            candidate = str(name).strip()
            if candidate and candidate not in seen:
                seen.add(candidate)
                discovered.append(candidate)

    if not discovered:
        discovered = ["Protagonist", "Supporting Character"]

    fallback_roles = ["protagonist", "supporting"]
    characters: list[dict[str, Any]] = []
    for index, name in enumerate(discovered):
        characters.append(
            {
                "name": name,
                "age": "Unknown",
                "personality_traits": ["Resilient", "Expressive"],
                "appearance": f"Cinematic portrait of {name}, detailed facial features, story-driven wardrobe, expressive eyes, natural posture.",
                "role": fallback_roles[index] if index < len(fallback_roles) else "supporting",
                "reference_style": "cinematic, realistic",
            }
        )
    return characters


def generate_script_segment(prompt: str, num_scenes: int = 3) -> dict:
    system_prompt = (
        "You are a screenplay generator. Return only valid JSON with no markdown, no explanation, and no code fences. "
        "The JSON must exactly follow this structure: {\"scenes\":[{\"scene_id\":1,\"location\":\"...\",\"time_of_day\":\"...\",\"characters\":[\"A\",\"B\"],\"action_description\":\"...\",\"dialogue\":[{\"speaker\":\"A\",\"line\":\"...\",\"visual_cue\":\"...\"}],\"mood\":\"...\"}],\"title\":\"...\",\"genre\":\"...\"}. "
        "Ensure the scenes are coherent, cinematic, and ready for downstream character and image generation."
    )
    user_prompt = (
        f"Create a story segment from this prompt: {prompt}\n"
        f"Generate exactly {num_scenes} scenes.\n"
        "Remember: output JSON only."
    )

    direct_candidate = _extract_json_candidate(prompt)
    try:
        direct_parsed = json.loads(direct_candidate)
        if isinstance(direct_parsed, dict) and isinstance(direct_parsed.get("scenes"), list):
            normalized = _normalize_script_structure(direct_parsed, num_scenes, prompt)
            print("[llm] Script input already structured. Normalized without regeneration.")
            return normalized
    except Exception:
        pass

    try:
        response_text = _call_llm(system_prompt, user_prompt)
        parsed = _parse_json_response(response_text)
        if not isinstance(parsed, dict):
            raise ValueError("Generated script was not a JSON object.")
        normalized = _normalize_script_structure(parsed, num_scenes, prompt)
        print("[llm] Groq script generation succeeded.")
        return normalized
    except Exception as exc:
        print(f"[llm] Groq script generation failed. Using fallback script. Reason: {exc}")
        return _normalize_script_structure(_fallback_script(prompt, num_scenes), num_scenes, prompt)


def validate_script_structure(script_text: str) -> dict:
    system_prompt = (
        "You are a script validator. Inspect the supplied script text and return only valid JSON. "
        "The response must be exactly: {\"valid\": true/false, \"errors\": [\"...\"], \"suggestions\": [\"...\"]}. "
        "Do not add markdown, commentary, or code fences."
    )
    user_prompt = (
        "Check whether the following text has the proper structure for a screenplay segment with title, genre, and scenes.\n\n"
        f"{script_text}"
    )

    try:
        response_text = _call_llm(system_prompt, user_prompt)
        parsed = _parse_json_response(response_text)
        if not isinstance(parsed, dict):
            raise ValueError("Validation response was not a JSON object.")
        parsed.setdefault("valid", False)
        parsed.setdefault("errors", [])
        parsed.setdefault("suggestions", [])
        print("[llm] Groq validation succeeded.")
        return parsed
    except Exception as exc:
        print(f"[llm] Groq validation failed. Using fallback validation. Reason: {exc}")
        return _fallback_validation(script_text)


def extract_characters(script: dict) -> list[dict]:
    system_prompt = (
        "You are a character extraction engine. Return only a valid JSON array with no markdown or code fences. "
        "Each element must follow this exact structure: {\"name\":\"...\",\"age\":\"...\",\"personality_traits\":[\"...\"],\"appearance\":\"detailed physical description for image generation\",\"role\":\"protagonist/antagonist/supporting\",\"reference_style\":\"cinematic, realistic\"}."
    )
    user_prompt = (
        "Extract the characters from the following script object and infer image-friendly descriptions.\n\n"
        f"{json.dumps(script, ensure_ascii=True, indent=2)}"
    )

    try:
        response_text = _call_llm(system_prompt, user_prompt)
        parsed = _parse_json_response(response_text)
        if isinstance(parsed, dict) and isinstance(parsed.get("characters"), list):
            parsed = parsed["characters"]
        if not isinstance(parsed, list):
            raise ValueError("Character extraction response was not a JSON array.")
        print("[llm] Groq character extraction succeeded.")
        return parsed
    except Exception as exc:
        print(f"[llm] Groq character extraction failed. Using fallback characters. Reason: {exc}")
        return _fallback_characters(script)
