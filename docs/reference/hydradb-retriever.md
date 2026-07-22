# `src/hydradb_retriever.py`

LangChain `BaseRetriever` backed by HydraDB.

```mermaid
flowchart LR
    A[User query] --> B[HydraDBRetriever._get_relevant_documents]
    B --> C[client.query]
    C --> D[Build Document objects]
    D --> E[Return list[Document]]
```

## Parameters

- `client`, `database`, `collection`
- `query_type`, `query_by`, `mode`, `graph_context`
- `metadata_filters`, `max_results`
