# Design: HydraDB Collection Cleanup Helpers and CLI

## Goal

Provide a reusable, testable way to empty HydraDB collections so the Udemy notebooks can be rerun without accumulating stale knowledge or memory sources. Because the HydraDB v2 SDK does not expose a direct "delete collection namespace" endpoint, the implementation deletes every source inside the target collection(s).

## Background

- `client.databases.collections(database=...)` lists collection names for a database.
- `client.context.list(database=..., collection=..., type=...)` paginates over sources.
- `client.context.delete(database=..., collection=..., ids=[...], type=...)` deletes sources by ID.
- Both `knowledge` and `memory` buckets exist; a collection may contain sources in either bucket.
- Knowledge responses use `sources` with `id`; memory responses use `user_memories` with `memory_id`.
- `client.databases.collections(...)` can be eventually consistent, so the cleanup helper re-lists collections when auto-discovering.
- The repo already has `tmp/cleanup_dbs.py` for deleting whole databases. The new work focuses on deleting sources *within* collections.

## Design

Add reusable helpers to `src/hydradb_helpers.py` and a thin CLI script at `tmp/cleanup_collections.py`.

### Helper API

```python
def list_collection_sources(
    client: HydraDB,
    database: str,
    collection: str,
    type_: str,
    page_size: int = 100,
) -> list[str]:
    """Return all source IDs in a collection for a given type."""

def delete_collection_sources(
    client: HydraDB,
    database: str,
    collection: str,
    ids: list[str],
    type_: str,
    batch_size: int = 100,
) -> None:
    """Delete a list of source IDs from a collection."""

def cleanup_collections(
    client: HydraDB,
    database: str,
    collections: list[str] | None = None,
    types: tuple[str, ...] = ("knowledge", "memory"),
    page_size: int = 100,
    delete_batch_size: int = 100,
    dry_run: bool = False,
    max_iterations: int = 5,
    poll_interval: float = 2.0,
) -> dict[str, dict[str, int]]:
    """Empty all sources from selected collections (or every collection if none are specified).

    Returns a nested dict mapping collection -> type -> number of deleted sources.
    When auto-discovering collections, re-lists and repeats while sources are still
    being found, to tolerate HydraDB's eventually-consistent collections API.
    """
```

- If `collections` is `None`, call `client.databases.collections(database)`, clean every returned collection, then re-list and repeat while sources are still being found (up to `max_iterations`).
- For each collection and each type in `types`:
  1. Paginate through `client.context.list` until no more sources.
  2. Collect source IDs from both `sources/id` (knowledge) and `user_memories/memory_id` (memory), and from both the top-level response and the `inner` wrapper used by some SDK responses.
  3. If not `dry_run`, batch-delete IDs via `client.context.delete`.
- `dry_run=True` lists what *would* be deleted without calling `delete`.

### CLI Script

`tmp/cleanup_collections.py`:

```bash
uv run python tmp/cleanup_collections.py \
  --database udemy_demo_db \
  [--collection user_123] \
  [--type knowledge|memory|both] \
  [--dry-run]
```

- Loads `HYDRA_DB_API_KEY` from `.env` via `load_dotenv(override=True)`.
- `--type both` maps to `("knowledge", "memory")`.
- Prints a summary: `collection | type | deleted | status`.
- Exits with non-zero code if the database cannot be reached.
- Prints a friendly message and exits 0 when no collections are found.

## Error Handling

- Missing `HYDRA_DB_API_KEY`: print an error and exit non-zero.
- Database not found: let the SDK `NotFoundError` propagate and print a helpful CLI message.
- Empty collection: report `0` deleted.
- No collections found: print a friendly message and exit 0.
- Partial delete failure: let the SDK exception surface.

## Testing

Add unit tests using `unittest.mock.MagicMock` (no live HydraDB account required):

- Delete all collections in a database.
- Delete a single selected collection.
- `--dry-run` does not call `context.delete`.
- Empty collection returns zero deletes.
- Pagination: more than one page of sources is fully deleted.
- Both `knowledge` and `memory` buckets are cleaned, including `user_memories`/`memory_id` for memories.
- Re-listing loops until no new collections/sources appear.
- No collections found returns an empty summary.

## Files Changed

- `src/hydradb_helpers.py` — add `list_collection_sources`, `delete_collection_sources`, `cleanup_collections`.
- `tmp/cleanup_collections.py` — new CLI script.
- `tests/test_helpers.py` — add unit tests for the new helpers.
