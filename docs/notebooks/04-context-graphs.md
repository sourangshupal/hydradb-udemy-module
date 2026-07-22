# 04 — Context Graphs

Shows graph traversal surfacing answers that vector search misses.

```mermaid
flowchart LR
    Q[What team owns the failed service?]
    Q --> A[graph_context=False]
    Q --> B[graph_context=True]
    A -->|misses| C[No owner found]
    B -->|traverses| D[Platform Team]
```

## Key flow

Ingest engineering notes → query with `graph_context=True` → inspect `query_paths` and `chunk_relations`.
