# Query Pipeline

A single `POST /query` call runs multiple retrieval stages.

```mermaid
flowchart LR
    A[User query] --> B{metadata_filters}
    B -->|scope| C[Vector search]
    B -->|scope| D[BM25 keyword]
    C --> E[Graph traversal]
    D --> E
    E --> F[Ranking]
    F --> G[Chunks + graph_context]
```

## Key parameters

- `type`: `"knowledge"`, `"memory"`, or `"all"`
- `query_by`: `"hybrid"` or `"text"`
- `mode`: `"thinking"` (deeper) or `"fast"`
- `graph_context`: include auto-extracted relationships
- `metadata_filters`: deterministic scoping
