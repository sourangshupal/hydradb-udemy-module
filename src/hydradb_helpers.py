"""Shared helpers for the HydraDB Udemy module.

Thin, synchronous wrappers around the HydraDB v2 Python SDK. They exist so
notebooks stay focused on concepts instead of polling loops.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from hydra_db import HydraDB
from hydra_db.errors import ConflictError


def _to_dict(obj: Any) -> Any:
    """Best-effort convert SDK/Pydantic objects to plain dicts/lists."""
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        dumped = obj.model_dump()
        if isinstance(dumped, dict):
            return dumped
        # ``model_dump`` returned a non-dict (e.g. a MagicMock in tests);
        # leave the object untouched so attribute access keeps working.
        return obj
    if hasattr(obj, "__dict__"):
        return vars(obj)
    return obj


def _get_value(obj: Any, key: str, default: Any = None) -> Any:
    """Read ``key`` from a dict or attribute from an object."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def create_and_wait_for_database(
    client: HydraDB,
    database: str,
    database_metadata_schema: list[dict[str, Any]] | None = None,
    poll_interval: float = 5.0,
    max_retries: int = 60,
) -> None:
    """Create a HydraDB database and block until it is ready for ingestion.

    Example:
        >>> create_and_wait_for_database(client, "udemy_demo_db")
    """
    try:
        client.databases.create(
            database=database,
            database_metadata_schema=database_metadata_schema or [],
        )
    except ConflictError:
        # Treat an already-existing database as idempotent.
        pass

    for _ in range(max_retries):
        status = client.databases.status(database=database)
        infra = status.data.infra
        if (
            infra.scheduler_status
            and infra.graph_status
            and infra.vectorstore_status.knowledge
            and infra.vectorstore_status.memories
        ):
            return
        time.sleep(poll_interval)

    raise TimeoutError(
        f"Database {database!r} not ready after {max_retries * poll_interval:.0f}s"
    )


def _extract_ids_from_ingest(result: Any) -> list[str]:
    """Return source ids from an ingest response."""
    data = _to_dict(result)
    payload = _get_value(data, "data", data)
    results = _get_value(payload, "results") or []
    ids = [_get_value(r, "id") for r in results if _get_value(r, "id")]
    if not ids:
        statuses = _get_value(payload, "statuses") or []
        ids = [_get_value(s, "id") for s in statuses if _get_value(s, "id")]
    return ids


def ingest_and_wait(
    client: HydraDB,
    database: str,
    type_: str,
    payload: dict[str, Any],
    collection: str | None = None,
    poll_interval: float = 2.0,
    max_retries: int = 120,
) -> list[str]:
    """Call `client.context.ingest` and poll until every item is indexed.

    `payload` is passed as keyword arguments to `client.context.ingest`
    (e.g. `{"documents": [...], "document_metadata": "..."}`).

    Example:
        >>> payload = {"documents": [...], "document_metadata": json.dumps([...])}
        >>> ids = ingest_and_wait(client, "db", "knowledge", payload)
    """
    result = client.context.ingest(
        type=type_,
        database=database,
        collection=collection,
        **payload,
    )
    ids = _extract_ids_from_ingest(result)
    if not ids:
        return []

    deadline = time.time() + (max_retries * poll_interval)
    while time.time() < deadline:
        status_result = client.context.status(database=database, ids=ids)
        status_data = _get_value(_to_dict(status_result), "data", {})
        statuses = _get_value(status_data, "statuses") or []
        if not statuses:
            time.sleep(poll_interval)
            continue

        done = {
            _get_value(s, "id"): _get_value(s, "indexing_status")
            for s in statuses
            if _get_value(s, "id")
        }
        if all(status == "completed" for status in done.values()):
            return ids
        if any(status == "errored" for status in done.values()):
            failed = [i for i, s in done.items() if s == "errored"]
            raise RuntimeError(f"Indexing failed for ids: {failed}")

        time.sleep(poll_interval)

    raise TimeoutError(f"Indexing not completed for ids: {ids}")


def build_context_string(result: Any) -> str:
    """Format a HydraDB query result into a single LLM-ready string.

    Mirrors the no-SDK example in the HydraDB docs so students can see how the
    response is structured. In production, prefer `hydra_db.helpers.build_string`.
    """
    result_dict = _to_dict(result)
    data = result_dict.get("data", result_dict)
    graph_context = data.get("graph_context") or {}

    query_paths = graph_context.get("query_paths", []) or []
    chunk_id_to_group_ids = graph_context.get("chunk_id_to_group_ids", {}) or {}
    chunk_relations = graph_context.get("chunk_relations", []) or []
    additional_context = data.get("additional_context") or {}
    chunks = data.get("chunks", []) or []

    lines: list[str] = []

    if query_paths:
        lines.append("=== ENTITY PATHS ===")
        for path in query_paths:
            triplets = path.get("triplets", []) or []
            parts = []
            for triplet in triplets:
                src = (triplet.get("source") or {}).get("name", "")
                tgt = (triplet.get("target") or {}).get("name", "")
                rel = triplet.get("relation", {}) or {}
                pred = rel.get("canonical_predicate", "")
                ctx = rel.get("context", "")
                line = f"[{src}] -> {pred} -> [{tgt}]"
                if ctx:
                    line += f": {ctx}"
                parts.append(line)
            lines.append("\n  ↳ ".join(parts))
        lines.append("")

    if chunks:
        lines.append("=== CONTEXT ===")
        for i, chunk in enumerate(chunks, start=1):
            source_title = chunk.get("source_title", "")
            chunk_content = chunk.get("chunk_content", "")
            chunk_uuid = chunk.get("chunk_uuid", "")

            lines.append(f"Chunk {i}")
            if source_title:
                lines.append(f"Source: {source_title}")
            lines.append(chunk_content)

            if chunk_uuid and chunk_id_to_group_ids and chunk_relations:
                group_ids = chunk_id_to_group_ids.get(chunk_uuid, [])
                relevant = [
                    r for r in chunk_relations if r.get("group_id") in group_ids
                ]
                if relevant:
                    lines.append("Graph Relations:")
                    for rel_group in relevant:
                        for triplet in rel_group.get("triplets", []) or []:
                            src = (triplet.get("source") or {}).get("name", "")
                            tgt = (triplet.get("target") or {}).get("name", "")
                            rel = triplet.get("relation", {}) or {}
                            pred = rel.get("canonical_predicate", "")
                            ctx = rel.get("context", "")
                            line = f"  [{src}] -> {pred} -> [{tgt}]"
                            if ctx:
                                line += f": {ctx}"
                            lines.append(line)

            extra_ids = chunk.get("extra_context_ids", []) or []
            if extra_ids and additional_context:
                lines.append("Extra Context:")
                for eid in extra_ids:
                    extra = additional_context.get(eid, {}) or {}
                    title = extra.get("source_title", "")
                    content = extra.get("chunk_content", "")
                    lines.append(f"  Related Context ({title}): {content}")

            lines.append("---")
            lines.append("")

    return "\n".join(lines)


def pretty_print_graph_paths(result: Any) -> None:
    """Render graph triplets from a query result to stdout.

    Example output:
        [EntityA] -> DEPENDS_ON -> [EntityB]
    """
    data = _to_dict(result).get("data", _to_dict(result))
    graph_context = data.get("graph_context") or {}
    query_paths = graph_context.get("query_paths", []) or []
    for path in query_paths:
        for triplet in path.get("triplets", []) or []:
            src = (triplet.get("source") or {}).get("name", "")
            tgt = (triplet.get("target") or {}).get("name", "")
            rel = triplet.get("relation", {}) or {}
            pred = rel.get("canonical_predicate", "")
            print(f"[{src}] -> {pred} -> [{tgt}]")


def ingest_directory(
    client: HydraDB,
    database: str,
    path: str | Path,
    type_: str = "knowledge",
    collection: str | None = None,
    metadata_fn: Callable[[Path], dict[str, Any]] | None = None,
    glob: str = "*",
    poll_interval: float = 2.0,
    max_retries: int = 120,
) -> list[str]:
    """Bulk-upload every file in `path` matching `glob`.

    Example:
        >>> ingest_directory(client, "db", "data/knowledge/product_docs")
    """
    root = Path(path)
    files = sorted(root.glob(glob))
    if not files:
        raise FileNotFoundError(f"No files matched {root / glob}")

    documents: list[tuple[str, Any, str]] = []
    metadata_entries: list[dict[str, Any]] = []

    for file_path in files:
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            content_type = "application/pdf"
        elif suffix in (".md", ".markdown"):
            content_type = "text/markdown"
        elif suffix == ".txt":
            content_type = "text/plain"
        else:
            content_type = "application/octet-stream"

        file_obj = open(file_path, "rb")
        documents.append((file_path.name, file_obj, content_type))

        entry: dict[str, Any] = {"id": file_path.stem}
        if metadata_fn:
            entry.update(metadata_fn(file_path))
        metadata_entries.append(entry)

    try:
        payload = {
            "documents": documents,
            "document_metadata": json.dumps(metadata_entries),
        }
        ids = ingest_and_wait(
            client,
            database=database,
            type_=type_,
            payload=payload,
            collection=collection,
            poll_interval=poll_interval,
            max_retries=max_retries,
        )
    finally:
        for _, file_obj, _ in documents:
            file_obj.close()

    return ids
