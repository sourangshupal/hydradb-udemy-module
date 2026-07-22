# 06 — Multi-Collection RAG & Metadata Filtering

Demonstrates strict isolation and deterministic scoping.

```mermaid
flowchart LR
    A[Create customer_a] --> B[Create customer_b]
    B --> C[Ingest into customer_a]
    C --> D[Query customer_b]
    D --> E[Zero results = isolation proven]
    C --> F[Query customer_a with metadata_filters]
    F --> G[Scoped results]
```
