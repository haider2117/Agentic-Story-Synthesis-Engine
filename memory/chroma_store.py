from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

import chromadb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
PERSIST_PATH = Path(PERSIST_DIR)
if not PERSIST_PATH.is_absolute():
    PERSIST_PATH = PROJECT_ROOT / PERSIST_PATH
PERSIST_PATH.mkdir(parents=True, exist_ok=True)

_client = chromadb.PersistentClient(path=str(PERSIST_PATH))
_scripts_collection = _client.get_or_create_collection(name="scripts")
_characters_collection = _client.get_or_create_collection(name="characters")
_COLLECTIONS = {
    "scripts": _scripts_collection,
    "characters": _characters_collection,
}


def _sanitize_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    if not metadata:
        return {}

    sanitized: dict[str, Any] = {}
    for key, value in metadata.items():
        if value is None or isinstance(value, (str, int, float, bool)):
            sanitized[key] = value
        else:
            sanitized[key] = json.dumps(value, ensure_ascii=True)
    return sanitized


def _embed_text(text: str, dimensions: int = 64) -> list[float]:
    vector = [0.0] * dimensions
    tokens = re.findall(r"[A-Za-z0-9']+", text.lower())
    if not tokens:
        tokens = [text.lower() or "empty"]

    for token in tokens:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        bucket = int(token_hash[:8], 16) % dimensions
        vector[bucket] += 1.0

    norm = sum(value * value for value in vector) ** 0.5
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def _get_collection(collection_name: str):
    collection = _COLLECTIONS.get(collection_name)
    if collection is None:
        collection = _client.get_or_create_collection(name=collection_name)
        _COLLECTIONS[collection_name] = collection
    return collection


def commit_to_memory(collection_name: str, doc_id: str, content: str, metadata: dict) -> bool:
    try:
        collection = _get_collection(collection_name)
        collection.upsert(
            ids=[str(doc_id)],
            documents=[content],
            metadatas=[_sanitize_metadata(metadata)],
            embeddings=[_embed_text(content)],
        )
        return True
    except Exception:
        return False


def query_memory(collection_name: str, query_text: str, n_results: int = 3) -> list[dict]:
    try:
        collection = _get_collection(collection_name)
        results = collection.query(
            query_embeddings=[_embed_text(query_text)],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
    except Exception:
        return []

    output: list[dict[str, Any]] = []
    ids = results.get("ids", [[]])
    documents = results.get("documents", [[]])
    metadatas = results.get("metadatas", [[]])
    distances = results.get("distances", [[]])

    for index, doc_id in enumerate(ids[0] if ids else []):
        output.append(
            {
                "doc_id": doc_id,
                "content": (documents[0][index] if documents and documents[0] else ""),
                "metadata": (metadatas[0][index] if metadatas and metadatas[0] else {}),
                "distance": (distances[0][index] if distances and distances[0] else None),
            }
        )
    return output
