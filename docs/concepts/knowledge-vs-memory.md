# Knowledge vs Memories

Use this decision tree to choose the right primitive.

```mermaid
flowchart TD
    A[What do you want to store?] --> B{Is it user-specific?}
    B -->|No| C[Knowledge]
    B -->|Yes| D{Raw signal or explicit fact?}
    D -->|Explicit fact| E[Memory infer=false]
    D -->|Raw conversation / log| F[Memory infer=true]
    C --> G[Query with type=knowledge]
    E --> H[Query with type=memory]
    F --> H
    H --> I[Or type=all for merged results]
    G --> I
```

| Dimension | Knowledge | Memories |
|---|---|---|
| Content type | Docs, PDFs, Slack, Notion, emails | Preferences, history, inferred traits |
| Scope | Database-wide | Per collection / user |
| Mutability | Stable reference | Compounds over time |
| Query `type` | `"knowledge"` | `"memory"` |
| `infer` flag | N/A | `true` = derive insight; `false` = store verbatim |
