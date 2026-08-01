# Instructor Notes: 08 — Capstone: Context-Aware Customer Support Agent

## Overview

- **Notebook:** `08_capstone_customer_support_agent.ipynb`
- **Video topic:** Build a production-style customer support agent that unifies product knowledge, customer memory, and graph context in a single LangGraph pipeline.
- **Teaching time:** 35–40 minutes
- **Type:** Capstone / full project
- **Prerequisites:** Students should have completed notebooks 01–07 and understand:
  - HydraDB's five primitives (Knowledge, Memories, Databases, Collections, Metadata)
  - The `client.query()` parameters: `type`, `query_by`, `mode`, `graph_context`, `collection`
  - Ingestion polling via `databases.create` → `databases.status` → `context.ingest` → `context.status`
  - LangGraph `StateGraph` basics (nodes, edges, state) from notebook 07
- **Course connection:** This is the capstone. It brings together every concept from the course—knowledge retrieval, memory personalization, context graphs, multi-tenant collection scoping, and LangChain/LangGraph integration—into one runnable support agent.
- **HydraDB docs to keep open:**
  - [Cookbook: Build Notion-style AI with HydraDB](https://docs.hydradb.com/cookbooks/v2/cookbook-04-build-notion-ai)
  - [Query API essentials](https://docs.hydradb.com/essentials/v2/query)

### Learning objectives

By the end of this session students should be able to:

1. Architect a HydraDB-backed agent that combines `type="knowledge"`, `type="memory"`, and `graph_context=True` in a single request flow.
2. Choose the right tenancy model (database-per-customer vs. collection-per-customer) for a B2B support use case and justify the trade-offs.
3. Implement a LangGraph state machine that retrieves context from HydraDB before generating an answer with an LLM.
4. Debug ingestion failures by checking `indexing_status` values and confirming that the same `collection` is passed to `context.status` for memory sources.
5. Decide when to use `infer=True` versus `infer=False` on memory ingestion, and explain the impact on queryability.
6. Apply the production checklist (secrets, retries, timeouts, tenant isolation) before shipping a support agent.

---

## Conceptual narrative

### The "why"

Imagine a tier-1 support agent at a SaaS company. A customer opens a chat and asks, "What already failed for this customer?" The agent needs three things at once: the company's official product documentation, that customer's specific ticket history, and an understanding of how product components relate to each other (e.g., the billing service depends on the auth service). Without all three, the answer is either generic, wrong, or unsafe.

Most production support stacks bolt these three sources together: a vector database for docs, a separate database for tickets, and a knowledge graph maintained by hand. HydraDB's pitch is that all three live in one system and are retrieved through one `client.query()` call. This notebook demonstrates that unification by building a small but complete LangGraph agent.

Use the deliberate tenancy contrast with notebook 06 as a teaching beat. In notebook 06, each customer got its own **database**—the strongest isolation, suitable when customers demand separate infrastructure or compliance boundaries. In this capstone, all customers share one database (`capstone_support`) and are isolated by **collection** (`customer_a`, `customer_b`). Collection-level isolation is cheaper to operate for many small tenants and is safe as long as every query explicitly scopes `collection`.

### Key definitions

- **Knowledge:** Database-wide shared context. In this notebook, the product docs under `data/capstone/product_docs/` become knowledge. Query with `type="knowledge"`.
- **Memories:** Per-collection context. Customer tickets and chat logs become memories, stored per customer. Query with `type="memory"` and the matching `collection`.
- **`infer` flag:** When `true`, HydraDB derives structured preferences or facts from raw text (e.g., turning a chat log into "this user prefers email support"). When `false`, the text is stored verbatim. The capstone uses `infer=True` for raw tickets and chat logs so they become structured, queryable memories, and `infer=False` for explicit preferences that must stay verbatim.
- **Context Graph:** Entity-relationship triplets extracted at ingestion time. Enabling `graph_context=True` lets the agent answer relational questions like "Which service depends on the Auth Service?" by traversing connected chunks.
- **Collection-per-customer tenancy:** One shared database, one collection per tenant. Cheaper than database-per-customer, but requires strict `collection` scoping on every query.
- **`build_string`:** `hydra_db.helpers.build_string` formats a HydraDB query result into a single LLM-ready string. The course's `build_context_string` helper mirrors this for notebooks that want explicit control.

---

## Mermaid workflow diagrams

### High-level architecture

```mermaid
flowchart LR
    subgraph Ingestion
        A[Product Docs] -->|ingest| K[(Knowledge)]
        T[Customer Tickets] -->|infer=True| M[(Memories)]
        C[Chat Logs] -->|infer=True| M
        I[Issue Relationships] -->|ingest| G[(Context Graph)]
    end

    subgraph Query Time
        K --> Q[HydraDB Query]
        M --> Q
        G --> Q
        Q --> L[LLM Answer]
    end

    style K fill:#e1f5fe
    style M fill:#fff3e0
    style G fill:#f3e5f5
```

### Original data/agent architecture

```mermaid
flowchart TB
    subgraph DataSources [Raw data]
        PD[Product docs]
        TK[Customer tickets]
        CL[Chat logs]
    end

    subgraph HydraDB [HydraDB: capstone_support]
        K[Knowledge]
        M_A[Memories: customer_a]
        M_B[Memories: customer_b]
        G[Context Graph]
    end

    subgraph Agent [LangGraph agent]
        NK[retrieve_knowledge]
        NM[retrieve_memory]
        GEN[generate]
    end

    PD -->|type=knowledge| K
    TK -->|type=memory collection=customer_a| M_A
    CL -->|type=memory collection=customer_a| M_A
    TK -->|type=memory collection=customer_b| M_B
    CL -->|type=memory collection=customer_b| M_B
    K --> NK
    G --> NK
    M_A --> NM
    M_B --> NM
    NK --> NM
    NM --> GEN
```

### LangGraph agent flow

```mermaid
flowchart LR
    START([START]) --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> END([END])

    retrieve_knowledge["Retrieve Knowledge\n(product docs)"]
    retrieve_memory["Retrieve Memory\n(customer history)"]
    generate["Generate Answer\n(LLM)"]
```

### Step-by-step cell/stage flow

```mermaid
flowchart LR
    A[Cell 1: load env & clients] --> B[Cell 2: architecture mermaid]
    B --> C[Cell 3: ingest_capstone]
    C --> D{Already populated?}
    D -->|yes| E[Skip ingestion]
    D -->|no| F[Ingest docs + memories]
    E --> G[Cell 4/5: build & visualize agent]
    F --> G
    G --> H[retrieve_knowledge]
    H --> I[retrieve_memory]
    I --> J[generate]
    J --> K[Cell 6: run scripted questions]
    K --> L[Cell 7/8: production & deployment panels]
```

### Tenancy decision tree

```mermaid
flowchart TD
    A[How should I isolate customer data?] --> B{Hard compliance boundary?}
    B -->|Yes| C[Database per customer]
    B -->|No| D{Many small tenants?}
    D -->|Yes| E[Collection per customer in one database]
    D -->|No| F[Database per customer for simplicity]
    E --> G[Scope every query with collection=customer_x]
    C --> H[Metadata for department scoping]
```

---

## Code walkthrough

### Setup / imports

```python
import os
import sys
from pathlib import Path

project_root = Path.cwd()
if project_root.name == "notebooks":
    project_root = project_root.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv(override=True)

required = {"HYDRA_DB_API_KEY", "OPENAI_API_KEY"}
missing = required - set(os.environ)
if missing:
    raise ValueError(f"Missing environment variables: {missing}. Copy .env.example to .env and fill it in.")

from hydra_db import HydraDB
from openai import OpenAI

from src.notebook_utils import (
    mermaid,
    print_info,
    print_section,
    print_success,
    print_table,
    print_title,
    print_warning,
)

client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
print_success("HydraDB and OpenAI clients ready.")
```

**Talking points:**
- Two clients: HydraDB owns context retrieval; OpenAI owns answer generation. Keep the distinction explicit.
- The `src` path insert is only needed because the notebooks run from the repo root. In a real package you would `pip install -e .` instead.
- Reiterate the rule: never commit API keys. The notebook checks for env vars first.
- The notebook now imports rich-formatting helpers (`print_section`, `print_success`, etc.) so students see polished output without writing boilerplate.

**Anticipated student question:** *Why do we need both `HydraDB` and `OpenAI` clients?*  
**Answer:** HydraDB retrieves context; the LLM turns that context into a natural-language answer. They are separate concerns by design.

### Core operation 1: one-shot ingestion with idempotency check

```python
from src.support_agent.ingest import ingest_capstone

print_section("Ingesting product docs, tickets, and chat logs")
print_info(
    "Memories carry an explicit 'infer' flag. Raw tickets and chat logs use "
    "infer=True so HydraDB extracts structured facts; explicit preferences "
    "use infer=False to stay verbatim."
)

def _collection_has_memories(collection: str, min_chunks: int = 1) -> bool:
    """Quick check to avoid re-ingesting when the notebook is re-run."""
    result = client.query(
        database="capstone_support",
        collection=collection,
        query="billing",
        type="memory",
        query_by="hybrid",
        mode="fast",
        max_results=min_chunks,
    )
    data = result.data if hasattr(result, "data") else result.get("data", {})
    chunks = getattr(data, "chunks", []) or data.get("chunks", [])
    return len(chunks) >= min_chunks

collections = ["customer_a", "customer_b"]
already_populated = all(_collection_has_memories(c) for c in collections)

if already_populated:
    print_warning(
        "capstone_support already has memory data; skipping ingestion to save time. "
        "If you want a fresh ingest, delete the database or collections first."
    )
else:
    ingest_capstone(
        client,
        database="capstone_support",
        data_root=project_root / "data" / "capstone",
    )

print_success("Capstone data ingestion complete.")
```

**Talking points:**
- `ingest_capstone` is the production-style wrapper: create database, wait for infra, upload product docs as knowledge, then loop over `customer_tickets` and `chat_logs` JSON files and upload each as a memory under a collection named after the file stem (`customer_a`, `customer_b`).
- This is where the tenancy model is encoded: one database, many collections.
- The helper polls `databases.status` and `context.status` so the notebook does not proceed until indexing is complete.
- The new idempotency check (`_collection_has_memories`) lets students re-run the notebook quickly. In production, this would be replaced by a persistent ingestion job or explicit re-index trigger.
- Memories use `infer=True` for raw tickets/chat logs so HydraDB extracts structured facts (preferred channel, past outages, billing plan). Explicit preferences use `infer=False` to stay verbatim.

**Anticipated student question:** *What happens if I run this cell twice?*  
**Answer:** The notebook now checks whether memory data already exists and skips ingestion if it does. Without that guard, memory ingestions would create additional items; there is no automatic de-duplication in the helper.

### Core operation 2: building and visualizing the LangGraph agent

```python
mermaid("""
flowchart LR
    START([START]) --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> END([END])

    retrieve_knowledge["Retrieve Knowledge\n(product docs)"]
    retrieve_memory["Retrieve Memory\n(customer history)"]
    generate["Generate Answer\n(LLM)"]
""")
```

```python
from langchain_openai import ChatOpenAI
from src.support_agent.graph import build_support_agent

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
graph = build_support_agent(client, llm)

print_info("Compiled LangGraph agent. Mermaid source from the graph itself:")
print(graph.get_graph().draw_mermaid())
```

**Talking points:**
- The graph has three nodes: `retrieve_knowledge`, `retrieve_memory`, and `generate`.
- The state is a `TypedDict`: it carries the question, the database/collection identifiers, the retrieved contexts, and the final answer.
- Drawing the graph with `.draw_mermaid()` is useful for live demos because students can see the pipeline before invoking it.
- The notebook also renders a hand-written Mermaid diagram first so students see the intended flow in the lesson materials.

```python
# Inside src/support_agent/graph.py
class SupportState(TypedDict):
    question: str
    customer_db: str
    user_collection: str
    knowledge_context: str
    memory_context: str
    answer: str
```

### Core operation 3: knowledge and memory retrieval nodes

```python
# From src/support_agent/nodes.py
def retrieve_knowledge(state: dict, client: HydraDB) -> dict:
    result = client.query(
        database=state["customer_db"],
        query=state["question"],
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        graph_context=True,
        max_results=10,
    )
    return {"knowledge_context": build_string(result)}


def retrieve_memory(state: dict, client: HydraDB) -> dict:
    result = client.query(
        database=state["customer_db"],
        collection=state["user_collection"],
        query=state["question"],
        type="memory",
        query_by="hybrid",
        mode="thinking",
        max_results=5,
    )
    return {"memory_context": build_string(result)}
```

**Talking points:**
- Knowledge is retrieved **without** a `collection` because it is database-wide.
- Memory **requires** `collection`; otherwise you would pull every customer's history.
- `graph_context=True` is enabled only for knowledge because the product docs contain the component/team relationships. Memory questions are usually factual, not relational.
- `build_string` (from `hydra_db.helpers`) converts the full query response into a single string the LLM can consume.

**Anticipated student question:** *Why is `graph_context=True` only on knowledge?*  
**Answer:** Product documentation contains the structural relationships (e.g., billing depends on auth). Tickets and chat logs are historical signals; graph traversal there is usually less useful and adds latency.

### Core operation 4: running scripted questions

```python
questions = [
    {
        "question": "Which service depends on the Auth Service?",
        "customer_db": "capstone_support",
        "user_collection": "customer_a",
        "type": "Graph traversal",
    },
    {
        "question": "What billing issue did this customer report?",
        "customer_db": "capstone_support",
        "user_collection": "customer_a",
        "type": "Memory recall",
    },
    {
        "question": "What already failed for this customer?",
        "customer_db": "capstone_support",
        "user_collection": "customer_a",
        "type": "Knowledge + memory (customer A)",
    },
    {
        "question": "What already failed for this customer?",
        "customer_db": "capstone_support",
        "user_collection": "customer_b",
        "type": "Knowledge + memory (customer B)",
    },
]

results = []
for q in questions:
    print_section(f"Running: {q['type']}")
    state_input = {k: v for k, v in q.items() if k in {"question", "customer_db", "user_collection"}}
    result = graph.invoke(state_input)
    results.append([
        q["user_collection"],
        q["type"],
        q["question"],
        result["answer"],
    ])
    print_success(f"Answer for {q['user_collection']}: {result['answer'][:120]}...")

print_section("Answer summary")
print_table(
    title="Support agent answers by customer and question type",
    columns=["Customer", "Type", "Question", "Answer"],
    rows=results,
)
```

**Talking points:**
- The first question tests graph context: the answer should mention a downstream service, not just a document.
- The second question tests memory recall from `infer=True` structured records.
- The third and fourth questions are identical but target different collections—this is the live proof of tenant isolation.
- `print_table` gives students a clean side-by-side summary instead of scrolling through raw prints.
- Notice that the question dictionary maps directly onto `SupportState`. LangGraph passes these keys through automatically.

### Core operation 5: production checklist

```python
from rich.panel import Panel
from rich.console import Console

console = Console()

checklist_text = """
[bold cyan]Security & Secrets[/bold cyan]
  • Store API keys in a secrets manager, never in notebooks or source control.
  • Rotate HydraDB tokens and OpenAI keys on a regular schedule.
  • Scope each key to the minimum required permissions.

[bold cyan]Reliability[/bold cyan]
  • Add exponential backoff and retries for HydraDB 429 rate-limit responses.
  • Set request timeouts on both HydraDB and OpenAI calls.
  • Monitor ingestion status in a background job, not the request path.

[bold cyan]Cost & Latency[/bold cyan]
  • Evaluate cost/latency trade-offs for mode="thinking" vs mode="fast".
  • Use max_results as a tunable knob; measure recall vs. latency.
  • Cache common knowledge queries where freshness allows.

[bold cyan]Tenant Isolation[/bold cyan]
  • Always pass collection explicitly for memory queries.
  • Choose database-per-customer for hard compliance boundaries.
  • Choose collection-per-customer for many lightweight tenants.
"""

console.print(Panel(checklist_text, title="Production Checklist", border_style="green"))
```

**Talking points:**
- Walk through each quadrant slowly. Ask students which items they already do in their current projects and which would be new.
- Emphasize that notebooks are for learning, but production code must handle secrets, retries, timeouts, and tenant isolation explicitly.

### Core operation 6: deployment considerations

```python
deployment_text = """
[bold cyan]Secrets manager[/bold cyan]
  • Load HYDRA_DB_API_KEY and OPENAI_API_KEY from Azure Key Vault, AWS Secrets Manager,
    or HashiCorp Vault at runtime. Inject them as environment variables in your container/VM.

[bold cyan]Background ingestion[/bold cyan]
  • Run ingestion in a worker (Celery, RQ, Temporal, Azure Container Apps job) rather than the web process.
  • Poll client.context.status(...) in the worker and emit metrics/alarms on failures.

[bold cyan]Timeouts & circuit breakers[/bold cyan]
  • Set explicit timeouts on every SDK call, especially client.query(...) in the request path.
  • Use a circuit breaker so a slow HydraDB region does not cascade into LLM failures.

[bold cyan]Observability[/bold cyan]
  • Trace each LangGraph step with LangSmith or OpenTelemetry.
  • Log the customer_db, collection, query, and number of retrieved chunks for debugging.
"""

console.print(Panel(deployment_text, title="Deployment Considerations", border_style="blue"))
```

**Talking points:**
- Moving from notebook to production means handling secrets, background jobs, and failure modes explicitly.
- The deployment panel is a good place to connect the capstone to real-world operations.

---

## Interactive moments

### Pause point 1
**Question:** Before running ingestion, ask students to predict: *"Why does the notebook check whether memory data already exists before calling `ingest_capstone`? What would go wrong if it always re-ingested?"*

### Pause point 2
**Question:** Before running the four scripted questions, ask students to predict: *"Will the graph-traversal question and the memory-recall question use the same HydraDB primitive? If not, which primitive does each use?"*

### Pause point 3
**Question:** Before running the final two questions, ask students to predict: *"Will customer_a and customer_b return the same answer to 'What already failed for this customer?' Why or why not?"*

### Live-coding prompt 1
**Idea:** Change `max_results` in `retrieve_memory` from 5 to 2 and re-run. Ask students to notice whether the answer becomes less specific. Then revert it.

### Live-coding prompt 2
**Idea:** Add a fifth question that uses `type="all"` (knowledge + memory merged) in a custom node. Compare the merged context against the sequential knowledge-then-memory flow.

### Live-coding prompt 3
**Idea:** Temporarily remove `collection=` from `retrieve_memory` and run a question. Show that the query is now unsafe (and will likely fail or leak data). Revert immediately.

### Discussion question 1
*Collection-per-customer is cheaper, but what could go wrong if a developer forgets to pass `collection` on a memory query? How would you catch that in code review?*

### Discussion question 2
*When would you choose `mode="fast"` over `mode="thinking"` for this support agent? What would you measure before deciding?*

### Discussion question 3
*The capstone uses `infer=True` for raw tickets and `infer=False` for explicit preferences. Give an example of a customer fact you would never want inferred, and one you would want inferred.*

---

## Common pitfalls & misconceptions

1. **Forgetting `collection` on memory queries** — A memory query without `collection` pulls from the entire database, leaking one customer's history into another's answer. Catch it by reviewing every `client.query(type="memory", ...)` call for a `collection` argument, and add an integration test that asserts `customer_a` queries never return `customer_b` text.

2. **Assuming `graph_context=True` is always better** — Graph traversal adds latency and can introduce noisy relationships for unstructured memory text. Use it when the question is relational ("which service depends on auth?"), skip it for simple factual lookups ("what is the refund policy?"). Catch overuse by profiling latency with and without the flag.

3. **Treating collection-level isolation as a compliance boundary** — Collections scope queries, but they share the same database infrastructure. If a customer requires hard isolation (SOC 2, HIPAA, contractual), use database-per-customer instead. Catch this by asking "Would I sign a security questionnaire on this design?"

4. **Using the wrong `infer` setting** — Raw tickets and chat logs should usually be `infer=True` so HydraDB extracts structured facts. Explicit preferences or contractual text should be `infer=False` so they are stored verbatim. Using `infer=True` on verbatim text can silently paraphrase away important nuance; using `infer=False` on messy logs leaves them harder to query.

5. **Re-ingesting on every notebook run** — Without an idempotency check, repeated runs create duplicate memories and skew answers. In production, use a worker that polls `context.status`, tracks ingestion jobs, and skips already-indexed content.

---

## Wrap-up & next steps

- **What we built:** A context-aware customer support agent that ingests product documentation as knowledge, tickets and chat logs as per-customer memories (with `infer=True`), and uses HydraDB's context graph to answer relational questions. The agent is implemented as a LangGraph state machine that retrieves knowledge, retrieves memory, and then generates an answer with an LLM.
- **Key takeaway:** One `client.query()` call can unify vector search, keyword search, and graph traversal; the remaining design work is choosing the right primitive (knowledge vs memory), the right inference mode (`infer=True` vs `infer=False`), and the right tenancy boundary (database vs collection).
- **Production readiness:** Before shipping, apply the production checklist (secrets, retries, timeouts, tenant isolation) and the deployment considerations (secrets manager, background ingestion, circuit breakers, observability).
- **Next notebook:** This is the final notebook in the module. Direct students to the course project or portfolio exercise: adapt the agent to their own domain by swapping in their product docs and support history, and decide whether database-per-customer or collection-per-customer fits their compliance and cost constraints.
