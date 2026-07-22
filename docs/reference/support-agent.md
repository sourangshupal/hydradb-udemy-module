# `src/support_agent/`

Capstone LangGraph agent package.

```mermaid
flowchart TB
    subgraph Package
        I[ingest.py] --> N[nodes.py]
        N --> G[graph.py]
    end
    I -->|ingest_capstone| H[HydraDB]
    G -->|build_support_agent| L[LangGraph]
```

## Files

- `ingest.py` — `ingest_capstone(client, database, data_root)`
- `nodes.py` — `retrieve_knowledge`, `retrieve_memory`, `generate`
- `graph.py` — `build_support_agent(client, llm)`
