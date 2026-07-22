# Context Graphs

HydraDB extracts entity-relationship triplets from unstructured text at ingestion time.

```mermaid
flowchart LR
    A[Ingest document] --> B[Chunk & embed]
    B --> C[Extract triplets]
    C --> D[Store graph]
    E[Query graph_context=true] --> F[Traverse relationships]
    F --> G[Return connected chunks]
```

## Example triplet

```
[Auth Service] --DEPENDS_ON--> [Billing Sync Service]
```

## When to use graph context

- Use it for relational or multi-hop questions ("What team owns the failed service?").
- Skip it for simple lookups to reduce latency.
