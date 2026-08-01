# `src/hydradb_helpers.py`

Shared synchronous wrappers around the HydraDB v2 Python SDK. They keep the notebooks focused on concepts instead of polling loops.

```mermaid
flowchart LR
    A[create_and_wait_for_database] --> B[client.databases.create]
    B --> C[client.databases.status poll]
    C --> D[Ready for ingestion]
    E[ingest_and_wait] --> F[client.context.ingest]
    F --> G[client.context.status poll]
    G --> H[Indexed or failed]
```

## `create_and_wait_for_database`

```python
create_and_wait_for_database(
    client: HydraDB,
    database: str,
    database_metadata_schema: list[dict[str, Any]] | None = None,
    poll_interval: float = 5.0,
    max_retries: int = 60,
) -> None
```

Create a HydraDB database and block until the scheduler, graph store, and both vector stores (`knowledge` and `memories`) report ready.

If the database already exists, the `ConflictError` is caught and treated as idempotent, so re-running a notebook is safe.

| Parameter | Default | Description |
|---|---|---|
| `client` | — | `HydraDB` client instance |
| `database` | — | Name of the database to create |
| `database_metadata_schema` | `None` | Optional list of metadata field definitions for the database |
| `poll_interval` | `5.0` | Seconds between status polls |
| `max_retries` | `60` | Maximum number of polls before raising `TimeoutError` |

## `ingest_and_wait`

```python
ingest_and_wait(
    client: HydraDB,
    database: str,
    type_: str,
    payload: dict[str, Any],
    collection: str | None = None,
    poll_interval: float = 2.0,
    max_retries: int = 120,
) -> list[str]
```

Call `client.context.ingest(...)` and poll `client.context.status(...)` until every uploaded item reaches a terminal state.

Returns the list of source IDs that were ingested.

| Parameter | Default | Description |
|---|---|---|
| `client` | — | `HydraDB` client instance |
| `database` | — | Target database |
| `type_` | — | `"knowledge"` or `"memory"` |
| `payload` | — | Keyword arguments passed to `client.context.ingest` (e.g. `{"documents": [...], "document_metadata": "..."}`) |
| `collection` | `None` | Collection name. **Required for memory sources** and must match the collection used at query time. |
| `poll_interval` | `2.0` | Seconds between status polls |
| `max_retries` | `120` | Maximum polls before raising `TimeoutError` |

### Status handling

`ingest_and_wait` treats two terminal statuses as failure:

- `"failed"` — the item failed to index.
- `"errored"` — the item produced an error during processing.

In both cases a `RuntimeError` is raised with the offending IDs. `"completed"` is the only success status.

!!! note "Memory sources need the collection"
    For memory sources, `client.context.status` must receive the same `collection` used during ingestion. The helper now passes `collection=collection` automatically.

## `ingest_directory`

```python
ingest_directory(
    client: HydraDB,
    database: str,
    path: str | Path,
    type_: str = "knowledge",
    collection: str | None = None,
    metadata_fn: Callable[[Path], dict[str, Any]] | None = None,
    glob: str = "*",
    poll_interval: float = 2.0,
    max_retries: int = 120,
) -> list[str]
```

Bulk-upload every file in `path` matching `glob`. Supported file types are `.pdf`, `.md`, `.markdown`, and `.txt`; other extensions are uploaded as `application/octet-stream`.

| Parameter | Default | Description |
|---|---|---|
| `client` | — | `HydraDB` client instance |
| `database` | — | Target database |
| `path` | — | Directory to scan |
| `type_` | `"knowledge"` | `"knowledge"` or `"memory"` |
| `collection` | `None` | Optional collection name |
| `metadata_fn` | `None` | Callable that receives each `Path` and returns a metadata dict |
| `glob` | `"*"` | File pattern to match inside `path` |
| `poll_interval` | `2.0` | Seconds between status polls |
| `max_retries` | `120` | Maximum polls before raising `TimeoutError` |

## `build_context_string`

```python
build_context_string(result: Any) -> str
```

Format a HydraDB `query()` response into a single LLM-ready string. The output includes:

- `=== ENTITY PATHS ===` — graph traversal triplets from `graph_context.query_paths`.
- `=== CONTEXT ===` — ranked chunks with source titles, content, and per-chunk graph relations.
- `Extra Context` — related chunks referenced by `extra_context_ids`.

This helper mirrors the no-SDK example in the HydraDB docs so students can see the response structure. In production, prefer `hydra_db.helpers.build_string`.

## `pretty_print_graph_paths`

```python
pretty_print_graph_paths(result: Any) -> None
```

Print the entity-relationship triplets from `graph_context.query_paths` to stdout, one per line:

```
[EntityA] -> DEPENDS_ON -> [EntityB]
```
