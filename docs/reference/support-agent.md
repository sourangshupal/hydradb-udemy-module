# `src/support_agent/`

Capstone LangGraph agent package that unifies product knowledge, customer memory, and graph context in one support-agent flow.

```mermaid
flowchart TB
    subgraph Package
        I[ingest.py] --> N[nodes.py]
        N --> G[graph.py]
        G --> X[__init__.py exports build_support_agent]
    end
    I -->|ingest_capstone| H[HydraDB]
    G -->|build_support_agent| L[LangGraph]
```

## Public export

```python
from src.support_agent import build_support_agent
```

`build_support_agent(client, llm)` is the only public symbol. It compiles and returns a `StateGraph` agent.

## `SupportState`

The LangGraph state is a `TypedDict` that flows through every node:

| Field | Type | Set by | Description |
|---|---|---|---|
| `question` | `str` | Caller | The customer's question |
| `customer_db` | `str` | Caller | Database that holds this customer's data |
| `user_collection` | `str` | Caller | Collection that isolates this user's memories |
| `knowledge_context` | `str` | `retrieve_knowledge` | Product docs context formatted as a string |
| `memory_context` | `str` | `retrieve_memory` | Customer history context formatted as a string |
| `answer` | `str` | `generate` | Final LLM-generated answer |

## Graph flow

```mermaid
stateDiagram-v2
    [*] --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> [*]
```

1. **`retrieve_knowledge`** — queries `type="knowledge"` with `graph_context=True` for product docs.
2. **`retrieve_memory`** — queries `type="memory"` scoped to `user_collection` for customer history.
3. **`generate`** — combines both context strings into a prompt and calls the LLM.

## `ingest_capstone`

```python
ingest_capstone(
    client: HydraDB,
    database: str,
    data_root: str | Path = "data/capstone",
) -> None
```

One-time ingestion helper in `src/support_agent/ingest.py`:

1. Creates `database` and waits for it to be ready.
2. Ingests `data_root/product_docs/` as knowledge.
3. Ingests `data_root/customer_tickets/*.json` and `data_root/chat_logs/*.json` as memories, one collection per JSON file.

The default `data_root` is `data/capstone`, which matches the notebook.

## `nodes.py`

- `retrieve_knowledge(state, client)` → returns `{"knowledge_context": ...}`
- `retrieve_memory(state, client)` → returns `{"memory_context": ...}`
- `generate(state, llm)` → returns `{"answer": ...}`

## Usage

```python
from hydra_db import HydraDB
from langchain_openai import ChatOpenAI
from src.support_agent import build_support_agent

client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
llm = ChatOpenAI(model="gpt-4o", api_key=os.environ["OPENAI_API_KEY"])

agent = build_support_agent(client, llm)

result = agent.invoke({
    "question": "What already failed for this customer?",
    "customer_db": "capstone_support",
    "user_collection": "customer_a",
})
print(result["answer"])
```
