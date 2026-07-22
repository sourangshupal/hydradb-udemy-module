# 07 — Integrating with LangChain & LangGraph

Replaces FAISS/Pinecone retriever with `HydraDBRetriever`.

```mermaid
flowchart LR
    A[User question] --> B[HydraDBRetriever]
    B --> C[format_docs]
    C --> D[Prompt]
    D --> E[LLM]
    E --> F[Answer]
```

## LangGraph agent

```mermaid
stateDiagram-v2
    [*] --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> [*]
```
