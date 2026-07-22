# 08 — Capstone: Customer Support Agent

Production-style agent using HydraDB as the unified context backend.

```mermaid
flowchart TB
    subgraph Data
        P[Product docs]
        T[Tickets]
        L[Chat logs]
    end
    subgraph HydraDB
        K[Knowledge]
        M[Memories per customer]
        G[Context Graph]
    end
    subgraph Agent
        A[LangGraph]
    end
    P --> K
    T --> M
    L --> M
    K --> A
    M --> A
    G --> A
```

## Demo questions

- "What already failed for this customer?" → memory recall
- "What team handles billing issues?" → graph traversal
- Same question for two customers → isolated, personalized answers
