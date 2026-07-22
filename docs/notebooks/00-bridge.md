# 00 — Bridge: Neo4j to HydraDB

Compares manual graph construction in Neo4j with HydraDB's automatic extraction.

```mermaid
flowchart LR
    subgraph Neo4j
        A[Parse PDF] --> B[Write Cypher]
        B --> C[Vector DB for search]
    end
    subgraph HydraDB
        D[Ingest PDF] --> E[Auto-extract graph]
        E --> F[Unified query]
    end
    Neo4j -.->|simpler| HydraDB
```

## Key takeaway

HydraDB stores unstructured content natively and combines vector + keyword + graph in one query.
