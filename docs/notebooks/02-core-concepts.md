# 02 — Core Concepts: The 5 Primitives

Walks through each primitive with small illustrative code snippets.

```mermaid
flowchart TB
    A[Open notebook] --> B[Knowledge vs Memories]
    B --> C[Query parameter reference]
    C --> D[Databases & Collections]
    D --> E[Metadata]
```

## Key code snippet

```python
result = client.query(
    database="udemy_intro_db",
    query="What are the five primitives?",
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
    graph_context=True,
    metadata_filters={},
)
```
