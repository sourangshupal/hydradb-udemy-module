# End-to-End Query Workflow

```mermaid
flowchart LR
    A[Question] --> B[client.query]
    B --> C[Result]
    C --> D[build_context_string]
    D --> E[LLM prompt]
    E --> F[Grounded answer]
```

## Types

- `type="knowledge"` — product docs
- `type="memory"` — user history
- `type="all"` — merged, ranked result
