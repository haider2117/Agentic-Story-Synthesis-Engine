from __future__ import annotations

import argparse
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


def _remove_file(path: Path, dry_run: bool) -> str:
    if not path.exists():
        return f"[skip] File not found: {path}"
    if dry_run:
        return f"[dry-run] Would delete file: {path}"
    path.unlink()
    return f"[ok] Deleted file: {path}"


def _remove_dir_contents(path: Path, dry_run: bool) -> list[str]:
    messages: list[str] = []
    if not path.exists():
        return [f"[skip] Directory not found: {path}"]

    entries = list(path.iterdir())
    if not entries:
        return [f"[ok] Directory already empty: {path}"]

    for entry in entries:
        if dry_run:
            messages.append(f"[dry-run] Would delete: {entry}")
            continue
        if entry.is_dir():
            shutil.rmtree(entry, ignore_errors=False)
        else:
            entry.unlink()
        messages.append(f"[ok] Deleted: {entry}")
    return messages


def _remove_dir(path: Path, dry_run: bool) -> str:
    if not path.exists():
        return f"[skip] Directory not found: {path}"
    if dry_run:
        return f"[dry-run] Would delete directory: {path}"
    shutil.rmtree(path, ignore_errors=False)
    return f"[ok] Deleted directory: {path}"


def cleanup(dry_run: bool = False) -> None:
    outputs_dir = PROJECT_ROOT / "outputs"
    images_dir = outputs_dir / "images"
    audio_dir = outputs_dir / "audio"
    raw_scenes_dir = outputs_dir / "raw_scenes"
    frames_dir = outputs_dir / "frames"
    task_graph_dir = outputs_dir / "task_graph"
    logs_dir = outputs_dir / "logs"
    scene_manifest = outputs_dir / "scene_manifest.json"
    character_db = outputs_dir / "character_db.json"
    chroma_db = PROJECT_ROOT / "chroma_db"

    print("=== Cleanup Started ===")
    print(f"Project root: {PROJECT_ROOT}")
    print(_remove_file(scene_manifest, dry_run))
    print(_remove_file(character_db, dry_run))
    for msg in _remove_dir_contents(images_dir, dry_run):
        print(msg)
    for msg in _remove_dir_contents(audio_dir, dry_run):
        print(msg)
    for msg in _remove_dir_contents(raw_scenes_dir, dry_run):
        print(msg)
    for msg in _remove_dir_contents(frames_dir, dry_run):
        print(msg)
    for msg in _remove_dir_contents(task_graph_dir, dry_run):
        print(msg)
    for msg in _remove_dir_contents(logs_dir, dry_run):
        print(msg)
    print(_remove_dir(chroma_db, dry_run))
    print("=== Cleanup Finished ===")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Delete generated run history for Phase 1 and Phase 2: output JSONs, images, audio, "
            "raw scenes, task/log artifacts, and chroma_db."
        )
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without deleting anything.",
    )
    args = parser.parse_args()
    cleanup(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
