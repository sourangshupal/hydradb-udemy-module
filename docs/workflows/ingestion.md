# End-to-End Ingestion Workflow

```mermaid
sequenceDiagram
    participant S as Student
    participant H as HydraDB
    S->>H: databases.create(database)
    loop until ready
        S->>H: databases.status(database)
    end
    S->>H: context.ingest(type, documents)
    loop until completed
        S->>H: context.status(ids)
    end
    H-->>S: queryable chunks + graph
```

## Retry & timeout

All helpers include `max_retries` and `poll_interval` so a slow job does not hang the notebook.
