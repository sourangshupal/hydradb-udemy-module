# 05 — Personalized RAG with Memories

Same query, different users, different answers.

```mermaid
flowchart LR
    A[Ingest Dana's memories] --> B[Ingest Sam's memories]
    B --> C[Query type=memory collection=ae_dana]
    C --> D[Business-focused answer]
    B --> E[Query type=memory collection=eng_sam]
    E --> F[Technical answer]
```

## Modes

- `infer=false`: store preference verbatim
- `infer=true`: derive structured preference from raw logs
