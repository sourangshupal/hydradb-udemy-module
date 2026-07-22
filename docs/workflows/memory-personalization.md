# Memory Personalization Workflow

```mermaid
flowchart LR
    A[Raw conversation] -->|infer=true| B[Derived preference]
    C[Explicit preference] -->|infer=false| D[Stored verbatim]
    B --> E[Memory store per collection]
    D --> E
    E --> F[Query type=memory collection=user]
    F --> G[Personalized context]
```

## Compounding effect

Ingesting a second memory for the same user shifts future query results, making the agent more accurate over time.
