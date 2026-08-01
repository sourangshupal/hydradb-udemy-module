# 08 — Capstone: Customer Support Agent

Production-style agent using HydraDB as the unified context backend.

```mermaid
flowchart TB
    subgraph Data
        P[Product docs]
        T[Tickets]
        L[Chat logs]
    end
    subgraph HydraDB [HydraDB: capstone_support]
        K[Knowledge]
        M_A[Memories: customer_a]
        M_B[Memories: customer_b]
        G[Context Graph]
    end
    subgraph Agent
        A[LangGraph]
    end
    P --> K
    T --> M_A
    L --> M_A
    T --> M_B
    L --> M_B
    K --> A
    M_A --> A
    M_B --> A
    G --> A
```

## Architecture

- **Product docs** → Knowledge (`type="knowledge"`)
- **Customer tickets + chat logs** → Memories (`type="memory"`, `infer=True`)
- **Product-issue relationships** → Context Graph (`graph_context=True`)
- **One shared database** (`capstone_support`), **one collection per customer**

This is a deliberate contrast with notebook 06:

| Notebook 06 | Capstone |
|---|---|
| One database per customer | One shared database |
| Collections per department | Collections per customer |
| Strongest isolation | Lighter-weight isolation |

Choose **database-per-customer** when tenants need hard infra or compliance boundaries. Choose **collection-per-customer** when you have many lightweight tenants sharing one workspace, as long as every query explicitly scopes `collection`.

## Step 1: Ingest capstone data

```python
from src.support_agent.ingest import ingest_capstone

ingest_capstone(client, database="capstone_support")
```

`ingest_capstone` does three things:

1. Creates `capstone_support` and waits for it to be ready.
2. Ingests `data/capstone/product_docs/` as knowledge.
3. Ingests `data/capstone/customer_tickets/*.json` and `data/capstone/chat_logs/*.json` as memories, one collection per JSON file.

## Step 2: Build and visualize the agent

```python
from langchain_openai import ChatOpenAI
from src.support_agent import build_support_agent

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
graph = build_support_agent(client, llm)

print(graph.get_graph().draw_mermaid())
```

The agent graph is:

```mermaid
stateDiagram-v2
    [*] --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> [*]
```

## Step 3: Run scripted support questions

```python
questions = [
    {
        "question": "What already failed for this customer?",
        "customer_db": "capstone_support",
        "user_collection": "customer_a",
    },
    {
        "question": "What team handles billing issues?",
        "customer_db": "capstone_support",
        "user_collection": "customer_a",
    },
    {
        "question": "What already failed for this customer?",
        "customer_db": "capstone_support",
        "user_collection": "customer_b",
    },
]

for q in questions:
    result = graph.invoke(q)
    print(f"\nQ: {q['question']} ({q['user_collection']})")
    print(f"A: {result['answer']}")
```

## Demo questions and the context they exercise

| Question | Context used |
|---|---|
| "What already failed for this customer?" | Memory recall per collection |
| "What team handles billing issues?" | Graph traversal across product docs |
| Same question for two customers | Isolated, personalized answers |

## Production checklist

- Store API keys in a secrets manager, never in notebooks.
- Add exponential backoff for HydraDB 429 rate limits.
- Monitor ingestion status in a background job rather than notebook polling.
- Evaluate cost/latency trade-offs for `mode="thinking"` vs `mode="fast"`.

## Recap

You built a context-aware customer support agent that combines knowledge, memory, and graph context — all isolated per customer — through a single HydraDB backend and a LangGraph flow.
