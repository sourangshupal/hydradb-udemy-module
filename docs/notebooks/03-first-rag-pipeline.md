# 03 — Building Your First RAG Pipeline

End-to-end ingest → query → answer.

```mermaid
flowchart LR
    A[Create database] --> B[Ingest product docs]
    B --> C[Wait for indexing]
    C --> D[Query knowledge]
    D --> E[build_context_string]
    E --> F[OpenAI completion]
    F --> G[Grounded answer]
```

## Comparison

Traditional RAG: Loader → Splitter → Embed → FAISS → Retrieve.

HydraDB: Ingest → Query.
