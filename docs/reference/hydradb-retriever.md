# `src/hydradb_retriever.py`

LangChain `BaseRetriever` backed by HydraDB.

```mermaid
flowchart LR
    A[User query] --> B[HydraDBRetriever._get_relevant_documents]
    B --> C[client.query]
    C --> D[Build Document objects]
    D --> E[Return list[Document]]
```

## `HydraDBRetriever`

```python
from src.hydradb_retriever import HydraDBRetriever

retriever = HydraDBRetriever(
    client=hydra_client,
    database="udemy_demo_db",
    collection="ae_dana",
    query_type="knowledge",
    query_by="hybrid",
    mode="thinking",
    graph_context=True,
    metadata_filters=None,
    max_results=10,
)
```

### Constructor parameters

| Parameter | Default | Description |
|---|---|---|
| `client` | — | `HydraDB` client instance |
| `database` | — | Database to query |
| `collection` | `None` | Optional collection. Required for memory queries. |
| `query_type` | `"knowledge"` | `"knowledge"`, `"memory"`, or `"all"` |
| `query_by` | `"hybrid"` | `"hybrid"` (vector + BM25) or `"text"` (keyword) |
| `mode` | `"thinking"` | `"thinking"` (deeper retrieval) or `"fast"` |
| `graph_context` | `True` | Include auto-extracted graph relationships |
| `metadata_filters` | `None` | Dictionary of deterministic metadata filters |
| `max_results` | `10` | Maximum chunks to return |

### Returned documents

Each returned `Document` has:

- `page_content` — the chunk text (`chunk_content`).
- `metadata` — a dictionary with:
  - `source_title`
  - `chunk_uuid`
  - `relevancy_score`
  - `graph_relations` — the `chunk_relations` entries whose `group_id` matches this chunk

The retriever preserves the server-returned chunk order so downstream rerankers or prompts see HydraDB's ranking.

### Usage in a chain

```python
retriever = HydraDBRetriever(client=client, database="udemy_demo_db")

def format_docs(docs):
    return "\n\n".join(d.page_content for d in docs)

prompt = ChatPromptTemplate.from_template("""
Answer the question using only the context below.

Context:
{context}

Question: {question}
""")

chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)
```
