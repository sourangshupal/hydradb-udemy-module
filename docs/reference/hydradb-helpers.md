# `src/hydradb_helpers.py`

Shared polling and formatting helpers used by the notebooks.

```mermaid
flowchart LR
    A[create_and_wait_for_database] --> B[databases.create]
    B --> C[databases.status poll]
    C --> D[Ready for ingestion]
```

## Functions

- `create_and_wait_for_database(client, database, ...)` — create a database and poll until ready.
- `ingest_and_wait(client, database, type_, payload, ...)` — ingest and poll until indexing completes.
- `build_context_string(result)` — convert a HydraDB query result into an LLM-ready string.
- `pretty_print_graph_paths(result)` — render graph triplets to stdout.
- `ingest_directory(client, database, path, ...)` — bulk-upload every file in a folder.
