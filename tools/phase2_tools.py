from __future__ import annotations

import json
import math
import os
import tempfile
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import requests
from imageio_ffmpeg import get_ffmpeg_exe

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUTS_ROOT = PROJECT_ROOT / "outputs"


def _ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_stem(text: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in text).strip("_")
    return cleaned or "scene"


def _scene_id(scene: dict[str, Any], index: int) -> str:
    value = scene.get("scene_id", index)
    return f"scene_{int(value):02d}"


def _dialogue_to_text(scene: dict[str, Any]) -> str:
    lines: list[str] = []
    for item in scene.get("dialogue", []):
        speaker = str(item.get("speaker", "Narrator")).strip() or "Narrator"
        line = str(item.get("line", "")).strip()
        if line:
            lines.append(f"{speaker}: {line}")
    if not lines:
        lines.append(str(scene.get("action_description", "Scene narration.")))
    return " ".join(lines)


def _write_tone_wav(path: Path, seconds: float = 4.0, frequency: float = 220.0) -> None:
    framerate = 22050
    amplitude = 12000
    sample_count = int(max(seconds, 1.0) * framerate)
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(framerate)
        for i in range(sample_count):
            sample = int(amplitude * math.sin((2.0 * math.pi * frequency * i) / framerate))
            wav_file.writeframesraw(sample.to_bytes(2, byteorder="little", signed=True))


def _run_ffmpeg(args: list[str]) -> bool:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        try:
            ffmpeg_bin = get_ffmpeg_exe()
        except Exception:
            ffmpeg_bin = None
    if not ffmpeg_bin:
        return False
    try:
        subprocess.run([ffmpeg_bin, *args], check=True, capture_output=True)
        return True
    except Exception:
        return False


def _find_character_image(scene_task: dict[str, Any], characters: list[dict[str, Any]]) -> str:
    images_dir = OUTPUTS_ROOT / "images"
    if not images_dir.exists():
        return ""

    known: dict[str, str] = {}
    for character in characters:
        name = str(character.get("name", "")).strip()
        if not name:
            continue
        stem = _safe_stem(name)
        path = images_dir / f"{stem}.png"
        if path.exists():
            known[name.lower()] = str(path)

    for candidate in scene_task.get("characters", []):
        key = str(candidate).strip().lower()
        if key in known:
            return known[key]
    return next(iter(known.values()), "")


def _extract_frames(video_path: Path, scene_id: str) -> str:
    frames_dir = _ensure_dir(OUTPUTS_ROOT / "frames" / _safe_stem(scene_id))
    pattern = frames_dir / "frame_%04d.jpg"
    ok = _run_ffmpeg(["-y", "-i", str(video_path), "-vf", "fps=1", str(pattern)])
    if ok:
        return str(frames_dir)
    return ""


def _download_freesound_preview(query: str) -> str:
    api_key = (os.getenv("FREESOUND_API_KEY") or "").strip()
    if not api_key:
        return ""
    try:
        params = {"query": query, "fields": "id,name,previews", "page_size": 1, "token": api_key}
        response = requests.get("https://freesound.org/apiv2/search/text/", params=params, timeout=45)
        response.raise_for_status()
        data = response.json()
        results = data.get("results", [])
        if not results:
            return ""
        preview_url = (
            results[0].get("previews", {}).get("preview-hq-mp3")
            or results[0].get("previews", {}).get("preview-lq-mp3")
            or ""
        )
        if not preview_url:
            return ""
        media = requests.get(preview_url, timeout=60)
        media.raise_for_status()
        fd, temp_path = tempfile.mkstemp(prefix="freesound_", suffix=".mp3")
        os.close(fd)
        Path(temp_path).write_bytes(media.content)
        return temp_path
    except Exception:
        return ""


def get_task_graph(script: dict[str, Any]) -> dict[str, Any]:
    scenes = script.get("scenes", []) if isinstance(script.get("scenes"), list) else []
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    tasks: list[dict[str, Any]] = []

    for index, raw_scene in enumerate(scenes, start=1):
        scene = raw_scene if isinstance(raw_scene, dict) else {}
        sid = _scene_id(scene, index)
        tasks.append(
            {
                "scene_id": sid,
                "scene_index": index,
                "location": scene.get("location", "unknown"),
                "mood": scene.get("mood", "dramatic"),
                "dialogue_text": _dialogue_to_text(scene),
                "characters": scene.get("characters", []),
                "visual_context": scene.get("visual_context", ""),
                "action_description": scene.get("action_description", ""),
            }
        )

        nodes.extend(
            [
                {"id": f"{sid}_voice", "type": "voice_synth"},
                {"id": f"{sid}_video", "type": "video_gen"},
                {"id": f"{sid}_face", "type": "face_swap"},
                {"id": f"{sid}_lipsync", "type": "lip_sync"},
            ]
        )
        edges.extend(
            [
                {"from": f"{sid}_voice", "to": f"{sid}_lipsync"},
                {"from": f"{sid}_video", "to": f"{sid}_face"},
                {"from": f"{sid}_face", "to": f"{sid}_lipsync"},
            ]
        )

    return {"tasks": tasks, "nodes": nodes, "edges": edges}


def voice_cloning_synthesizer(scene_task: dict[str, Any]) -> dict[str, Any]:
    audio_dir = _ensure_dir(OUTPUTS_ROOT / "audio")
    scene_id = str(scene_task.get("scene_id", "scene_00"))
    wav_path = audio_dir / f"{_safe_stem(scene_id)}.wav"
    text = str(scene_task.get("dialogue_text", "Narration unavailable."))

    api_key = (os.getenv("ELEVENLABS_API_KEY") or "").strip()
    voice_id = (os.getenv("ELEVENLABS_VOICE_ID") or "EXAVITQu4vr4xnSDxMaL").strip()
    model_id = (os.getenv("ELEVENLABS_MODEL_ID") or "eleven_multilingual_v2").strip()

    if not api_key:
        _write_tone_wav(wav_path)
        return {"ok": False, "path": str(wav_path), "provider": "fallback", "reason": "missing ELEVENLABS_API_KEY"}

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
    payload = {"text": text, "model_id": model_id}
    ambience_query = str(scene_task.get("mood") or scene_task.get("location") or "city ambience")
    preview_path = _download_freesound_preview(ambience_query)
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=90)
        response.raise_for_status()
        mp3_path = wav_path.with_suffix(".mp3")
        mp3_path.write_bytes(response.content)
        converted = _run_ffmpeg(["-y", "-i", str(mp3_path), str(wav_path)])
        mixed = False
        if converted and preview_path:
            mixed = _run_ffmpeg(
                [
                    "-y",
                    "-i",
                    str(wav_path),
                    "-i",
                    preview_path,
                    "-filter_complex",
                    "amix=inputs=2:duration=shortest:weights=1 0.25",
                    str(wav_path),
                ]
            )
        if converted and wav_path.exists():
            try:
                mp3_path.unlink()
            except Exception:
                pass
            if preview_path:
                try:
                    Path(preview_path).unlink(missing_ok=True)
                except Exception:
                    pass
            return {
                "ok": True,
                "path": str(wav_path),
                "provider": "elevenlabs",
                "ambience_layered": mixed,
            }
        _write_tone_wav(wav_path)
        return {"ok": False, "path": str(wav_path), "provider": "fallback", "reason": "ffmpeg unavailable for mp3->wav"}
    except Exception as exc:
        _write_tone_wav(wav_path)
        return {"ok": False, "path": str(wav_path), "provider": "fallback", "reason": str(exc)}
    finally:
        if preview_path:
            try:
                Path(preview_path).unlink(missing_ok=True)
            except Exception:
                pass


def query_stock_footage(scene_task: dict[str, Any]) -> dict[str, Any]:
    raw_dir = _ensure_dir(OUTPUTS_ROOT / "raw_scenes")
    scene_id = str(scene_task.get("scene_id", "scene_00"))
    mp4_path = raw_dir / f"{_safe_stem(scene_id)}.mp4"
    query = str(scene_task.get("location") or scene_task.get("mood") or "cinematic city")

    api_key = (os.getenv("PEXELS_API_KEY") or "").strip()
    if not api_key:
        mp4_path.write_bytes(b"")
        return {"ok": False, "path": str(mp4_path), "provider": "fallback", "reason": "missing PEXELS_API_KEY"}

    search_url = "https://api.pexels.com/v1/videos/search"
    headers = {"Authorization": api_key}
    params = {"query": query, "per_page": 1, "orientation": "landscape"}
    try:
        response = requests.get(search_url, headers=headers, params=params, timeout=45)
        response.raise_for_status()
        data = response.json()
        videos = data.get("videos", [])
        if not videos:
            raise RuntimeError("No Pexels videos found for query.")
        files = videos[0].get("video_files", [])
        if not files:
            raise RuntimeError("No downloadable video file in Pexels response.")
        best = max(files, key=lambda item: int(item.get("width", 0)) * int(item.get("height", 0)))
        download_url = best.get("link")
        if not download_url:
            raise RuntimeError("Missing video file URL in Pexels response.")
        media_response = requests.get(str(download_url), timeout=120)
        media_response.raise_for_status()
        mp4_path.write_bytes(media_response.content)
        frames_dir = _extract_frames(mp4_path, scene_id)
        return {"ok": True, "path": str(mp4_path), "provider": "pexels", "frames_dir": frames_dir}
    except Exception as exc:
        mp4_path.write_bytes(b"")
        return {"ok": False, "path": str(mp4_path), "provider": "fallback", "reason": str(exc)}


def identity_validator(scene_task: dict[str, Any], characters: list[dict[str, Any]]) -> dict[str, Any]:
    wanted = {str(name).strip() for name in scene_task.get("characters", []) if str(name).strip()}
    known = {str(item.get("name", "")).strip() for item in characters if str(item.get("name", "")).strip()}
    missing = sorted(name for name in wanted if name not in known)
    return {"ok": len(missing) == 0, "missing_characters": missing}


def face_swapper(scene_task: dict[str, Any], video_path: str, characters: list[dict[str, Any]]) -> dict[str, Any]:
    # Lightweight visual identity mapping: overlay primary character portrait.
    validation = identity_validator(scene_task, characters)
    video_file = Path(video_path)
    if not video_file.exists() or video_file.stat().st_size == 0:
        return {
            "ok": False,
            "path": video_path,
            "provider": "passthrough",
            "validation": validation,
            "reason": "missing video input",
        }

    image_path = _find_character_image(scene_task, characters)
    if image_path:
        out_path = video_file.with_name(video_file.stem + "_facemapped.mp4")
        ok = _run_ffmpeg(
            [
                "-y",
                "-i",
                str(video_file),
                "-i",
                image_path,
                "-filter_complex",
                "[1:v]scale=220:-1[ov];[0:v][ov]overlay=W-w-20:20",
                "-c:a",
                "copy",
                str(out_path),
            ]
        )
        if ok and out_path.exists():
            return {
                "ok": validation.get("ok", False),
                "path": str(out_path),
                "provider": "overlay_mapper",
                "validation": validation,
            }

    return {
        "ok": validation.get("ok", False),
        "path": video_path,
        "provider": "passthrough",
        "validation": validation,
    }


def lip_sync_aligner(scene_task: dict[str, Any], video_path: str, audio_path: str) -> dict[str, Any]:
    lipsync_dir = _ensure_dir(OUTPUTS_ROOT / "raw_scenes")
    scene_id = str(scene_task.get("scene_id", "scene_00"))
    out_path = lipsync_dir / f"{_safe_stem(scene_id)}_lipsynced.mp4"

    # If we have ffmpeg and a non-empty video, mux it with audio. Otherwise create a placeholder artifact.
    video_file = Path(video_path)
    audio_file = Path(audio_path)
    has_video = video_file.exists() and video_file.stat().st_size > 0
    has_audio = audio_file.exists() and audio_file.stat().st_size > 0
    if has_video and has_audio:
        ok = _run_ffmpeg(
            [
                "-y",
                "-i",
                str(video_file),
                "-i",
                str(audio_file),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(out_path),
            ]
        )
        if ok and out_path.exists():
            frames_dir = _extract_frames(out_path, f"{scene_id}_lipsync")
            return {"ok": True, "path": str(out_path), "provider": "ffmpeg_mux", "frames_dir": frames_dir}

    # Fallback: if original video exists copy it, else create empty MP4 artifact.
    if has_video:
        shutil.copyfile(video_file, out_path)
        return {"ok": False, "path": str(out_path), "provider": "video_passthrough", "reason": "mux unavailable"}

    out_path.write_bytes(b"")
    return {"ok": False, "path": str(out_path), "provider": "placeholder", "reason": "no video available"}


def write_task_graph_log(task_graph: dict[str, Any]) -> str:
    log_dir = _ensure_dir(OUTPUTS_ROOT / "task_graph")
    log_path = log_dir / "task_graph.json"
    with log_path.open("w", encoding="utf-8") as f:
        json.dump(task_graph, f, ensure_ascii=True, indent=2)
    return str(log_path)
