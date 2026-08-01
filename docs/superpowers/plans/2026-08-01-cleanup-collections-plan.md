# HydraDB Collection Cleanup Helpers and CLI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add reusable helpers and a CLI script that empty HydraDB collections by deleting every knowledge/memory source inside them, since the v2 SDK has no direct collection-delete endpoint.

**Architecture:** Three new helper functions live in `src/hydradb_helpers.py` (list sources, delete source IDs, orchestrate cleanup). A thin argparse CLI at `tmp/cleanup_collections.py` loads `.env`, builds a `HydraDB` client, and calls the helpers. Unit tests in `tests/test_helpers.py` mock the SDK.

**Tech Stack:** Python 3.12, `hydra_db` SDK v2, `python-dotenv`, `pytest`, `unittest.mock`.

---

## File map

- `src/hydradb_helpers.py` — add `list_collection_sources`, `delete_collection_sources`, `cleanup_collections`.
- `tmp/cleanup_collections.py` — new CLI entry point.
- `tests/test_helpers.py` — add unit tests for the new helpers.

---

## Task 1: Add collection cleanup helpers to `src/hydradb_helpers.py`

**Files:**
- Modify: `src/hydradb_helpers.py`

- [ ] **Step 1: Add `list_collection_sources`**

Append after `ingest_directory`:

```python
def list_collection_sources(
    client: HydraDB,
    database: str,
    collection: str,
    type_: str,
    page_size: int = 100,
) -> list[str]:
    """Return every source ID in `collection` for the given bucket type.

    Paginates through `client.context.list` using `pagination.has_next`.
    """
    ids: list[str] = []
    page = 1
    while True:
        result = client.context.list(
            database=database,
            collection=collection,
            type=type_,
            page=page,
            page_size=page_size,
        )
        data = _to_dict(result)
        payload = _get_value(data, "data", {})
        sources = _get_value(payload, "sources") or []
        for source in sources:
            source_id = _get_value(source, "id")
            if source_id:
                ids.append(source_id)

        pagination = _get_value(payload, "pagination") or {}
        if not _get_value(pagination, "has_next"):
            break
        page += 1
    return ids
```

- [ ] **Step 2: Add `delete_collection_sources`**

```python
def delete_collection_sources(
    client: HydraDB,
    database: str,
    collection: str,
    ids: list[str],
    type_: str,
    batch_size: int = 100,
) -> None:
    """Delete source IDs from a collection in fixed-size batches."""
    for i in range(0, len(ids), batch_size):
        batch = ids[i : i + batch_size]
        client.context.delete(
            database=database,
            collection=collection,
            ids=batch,
            type=type_,
        )
```

- [ ] **Step 3: Add `cleanup_collections`**

```python
def cleanup_collections(
    client: HydraDB,
    database: str,
    collections: list[str] | None = None,
    types: tuple[str, ...] = ("knowledge", "memory"),
    page_size: int = 100,
    delete_batch_size: int = 100,
    dry_run: bool = False,
) -> dict[str, dict[str, int]]:
    """Empty all sources from selected collections (or every collection).

    Returns a nested dict mapping collection -> type -> number of sources
    removed (or that would be removed when `dry_run=True`).
    """
    if collections is None:
        collections_response = client.databases.collections(database=database)
        collections = _get_value(
            _get_value(_to_dict(collections_response), "data", {}),
            "collections",
        ) or []
        collections = [c for c in collections if c]

    if not collections:
        raise ValueError(f"No collections found for database {database!r}")

    summary: dict[str, dict[str, int]] = {}
    for collection in collections:
        summary[collection] = {}
        for type_ in types:
            ids = list_collection_sources(
                client,
                database,
                collection,
                type_,
                page_size=page_size,
            )
            if ids and not dry_run:
                delete_collection_sources(
                    client,
                    database,
                    collection,
                    ids,
                    type_,
                    batch_size=delete_batch_size,
                )
            summary[collection][type_] = len(ids)
    return summary
```

- [ ] **Step 4: Verify the module imports cleanly**

Run: `uv run python -c "from src.hydradb_helpers import cleanup_collections"`
Expected: no output, exit 0.

---

## Task 2: Create the CLI script `tmp/cleanup_collections.py`

**Files:**
- Create: `tmp/cleanup_collections.py`

- [ ] **Step 1: Write the script**

```python
"""CLI to empty HydraDB collections.

Example:
    uv run python tmp/cleanup_collections.py --database udemy_demo_db --dry-run
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from hydra_db import HydraDB
from hydra_db.errors import NotFoundError

load_dotenv(override=True)

# Allow importing src.* when the script is run from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hydradb_helpers import cleanup_collections


def main() -> None:
    parser = argparse.ArgumentParser(description="Empty HydraDB collections.")
    parser.add_argument("--database", required=True, help="Database name")
    parser.add_argument("--collection", help="Specific collection to empty")
    parser.add_argument(
        "--type",
        choices=["knowledge", "memory", "both"],
        default="both",
        help="Bucket to clean",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List what would be deleted without deleting",
    )
    args = parser.parse_args()

    api_key = os.environ.get("HYDRA_DB_API_KEY")
    if not api_key:
        print("Error: HYDRA_DB_API_KEY is not set.", file=sys.stderr)
        sys.exit(1)

    types = ("knowledge", "memory") if args.type == "both" else (args.type,)
    collections = [args.collection] if args.collection else None

    client = HydraDB(token=api_key)
    try:
        summary = cleanup_collections(
            client,
            database=args.database,
            collections=collections,
            types=types,
            dry_run=args.dry_run,
        )
    except NotFoundError as exc:
        print(
            f"Error: database {args.database!r} not found. {exc}",
            file=sys.stderr,
        )
        sys.exit(1)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"{'Collection':<20} {'Type':<10} {'Deleted':<10}")
    print("-" * 40)
    for collection, type_counts in summary.items():
        for type_, count in type_counts.items():
            print(f"{collection:<20} {type_:<10} {count:<10}")

    if args.dry_run:
        print("\nDry run complete. No sources were deleted.")
    else:
        print("\nCleanup complete.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify the script parses arguments**

Run: `uv run python tmp/cleanup_collections.py --help`
Expected: help text is printed and exits 0.

---

## Task 3: Add unit tests for the cleanup helpers

**Files:**
- Modify: `tests/test_helpers.py`

- [ ] **Step 1: Import the new helpers**

Update the import block:

```python
from src.hydradb_helpers import (
    build_context_string,
    cleanup_collections,
    create_and_wait_for_database,
    ingest_and_wait,
    list_collection_sources,
)
```

- [ ] **Step 2: Add pagination-aware list helper test**

```python
def test_list_collection_sources_paginates():
    client = MagicMock()
    client.context.list.side_effect = [
        MagicMock(
            data=MagicMock(
                sources=[{"id": "a"}, {"id": "b"}],
                pagination=MagicMock(has_next=True),
            )
        ),
        MagicMock(
            data=MagicMock(
                sources=[{"id": "c"}],
                pagination=MagicMock(has_next=False),
            )
        ),
    ]

    ids = list_collection_sources(client, "db", "coll", "knowledge", page_size=2)

    assert ids == ["a", "b", "c"]
    assert client.context.list.call_count == 2
    client.context.list.assert_any_call(
        database="db",
        collection="coll",
        type="knowledge",
        page=1,
        page_size=2,
    )
```

- [ ] **Step 3: Add cleanup all collections test**

```python
def test_cleanup_collections_deletes_all_collections_and_types():
    client = MagicMock()
    client.databases.collections.return_value = MagicMock(
        data=MagicMock(collections=["coll-a", "coll-b"])
    )
    client.context.list.side_effect = [
        # coll-a knowledge
        MagicMock(
            data=MagicMock(
                sources=[{"id": "k1"}],
                pagination=MagicMock(has_next=False),
            )
        ),
        # coll-a memory
        MagicMock(
            data=MagicMock(
                sources=[{"id": "m1"}, {"id": "m2"}],
                pagination=MagicMock(has_next=False),
            )
        ),
        # coll-b knowledge
        MagicMock(
            data=MagicMock(
                sources=[],
                pagination=MagicMock(has_next=False),
            )
        ),
        # coll-b memory
        MagicMock(
            data=MagicMock(
                sources=[{"id": "m3"}],
                pagination=MagicMock(has_next=False),
            )
        ),
    ]

    summary = cleanup_collections(client, "db", page_size=10)

    assert summary == {
        "coll-a": {"knowledge": 1, "memory": 2},
        "coll-b": {"knowledge": 0, "memory": 1},
    }
    client.context.delete.assert_any_call(
        database="db",
        collection="coll-a",
        ids=["k1"],
        type="knowledge",
    )
    client.context.delete.assert_any_call(
        database="db",
        collection="coll-a",
        ids=["m1", "m2"],
        type="memory",
    )
    client.context.delete.assert_any_call(
        database="db",
        collection="coll-b",
        ids=["m3"],
        type="memory",
    )
```

- [ ] **Step 4: Add selected collection test**

```python
def test_cleanup_collections_selected_collection_only():
    client = MagicMock()
    client.context.list.return_value = MagicMock(
        data=MagicMock(
            sources=[{"id": "x"}],
            pagination=MagicMock(has_next=False),
        )
    )

    summary = cleanup_collections(
        client,
        "db",
        collections=["only-me"],
        types=("knowledge",),
    )

    assert summary == {"only-me": {"knowledge": 1}}
    client.databases.collections.assert_not_called()
    client.context.delete.assert_called_once_with(
        database="db",
        collection="only-me",
        ids=["x"],
        type="knowledge",
    )
```

- [ ] **Step 5: Add dry-run test**

```python
def test_cleanup_collections_dry_run_does_not_delete():
    client = MagicMock()
    client.databases.collections.return_value = MagicMock(
        data=MagicMock(collections=["coll"])
    )
    client.context.list.return_value = MagicMock(
        data=MagicMock(
            sources=[{"id": "a"}],
            pagination=MagicMock(has_next=False),
        )
    )

    summary = cleanup_collections(client, "db", dry_run=True)

    assert summary == {"coll": {"knowledge": 1, "memory": 1}}
    client.context.delete.assert_not_called()
```

- [ ] **Step 6: Add empty collections error test**

```python
def test_cleanup_collections_raises_when_no_collections():
    client = MagicMock()
    client.databases.collections.return_value = MagicMock(
        data=MagicMock(collections=[])
    )

    with pytest.raises(ValueError, match="No collections found"):
        cleanup_collections(client, "db")
```

- [ ] **Step 7: Run the full test suite**

Run: `uv run pytest tests/test_helpers.py -q`
Expected: all tests pass.

---

## Spec coverage self-check

- Reusable helpers in `src/hydradb_helpers.py`: Task 1.
- CLI script in `tmp/cleanup_collections.py`: Task 2.
- Both `knowledge` and `memory` buckets cleaned: default `types` and tests.
- `--dry-run` support: `cleanup_collections(dry_run=True)` and CLI flag.
- Selected/all collection modes: `collections` argument and CLI `--collection`.
- Error handling (missing API key, database not found, no collections): CLI and helper tests.
- Unit tests with mocks: Task 3.
