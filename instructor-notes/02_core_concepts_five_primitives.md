# Instructor Notes: Core Concepts — The 5 Primitives

## Overview

- **Notebook:** `02_core_concepts_five_primitives.ipynb`
- **Video topic:** Introduce HydraDB’s five primitives and the query/ingestion mental model.
- **Teaching time:** 20–25 minutes
- **Type:** Theory with short runnable snippets
- **Prerequisites:**
  - Notebook `01_introduction_to_hydradb.ipynb` completed (HydraDB client installed, API key set).
  - Basic Python comfort and familiarity with `.env` files.
  - Rough idea of what vector search and RAG are (course Sections 6–7 on vector DBs; Section 26 on graph DBs).
- **Course connection:** This is the “vocabulary lesson.” Before students build a full RAG pipeline in `03_first_rag_pipeline.ipynb`, they need the conceptual map of Knowledge, Memories, Databases, Collections, Metadata, and the single `client.query()` call.

### Learning objectives

By the end of this session students should be able to:

1. Name the five HydraDB primitives and explain the difference between Knowledge and Memories.
2. Choose a multi-tenancy layout (B2B vs B2C) using `database` and `collection` correctly.
3. Read a `client.query(...)` call and identify what each parameter controls.
4. Select appropriate `type`, `query_by`, and `mode` values for common retrieval scenarios.
5. Find the HydraDB documentation for architecture and query API details.

---

## Conceptual narrative

### The “why”

Most students have already used a vector database to store chunks of documents and search them. The natural next step in production is adding users, permissions, conversation history, keyword fallback, and graph relationships. Usually that means stitching together four or five different tools. HydraDB’s pitch is that those pieces collapse into five primitives that always talk to each other through one query endpoint.

Use a real-world analogy: a hospital. **Knowledge** is the shared medical reference library everyone trusts. **Memories** are individual patient charts — per-patient, compounding over time. **Databases** are separate hospital buildings, **collections** are floors or departments inside one building, and **metadata** is the chart-color coding that lets staff instantly pull “all cardiac patients on the third floor.” If a resident asks a question, the hospital runs one lookup that checks the chart color, searches the medical library, scans the patient chart, and follows cross-references to related cases — then returns a ranked answer.

### Key definitions

- **Knowledge:** Database-wide reference context — docs, PDFs, Slack exports, Notion pages. Query with `type="knowledge"`.
- **Memories:** Per-collection (usually per-user) context — preferences, history, inferred traits. Query with `type="memory"`.
- **Infer flag (`infer`):** Only applies to memories. `true` means HydraDB extracts structured preferences from raw text; `false` stores the text verbatim.
- **Database:** An isolated workspace. Data in one database cannot leak into another.
- **Collection:** A partition inside a database — a department, a user, a team.
- **Metadata:** Key/value scoping information used for deterministic filtering before ranking.
- **Query pipeline:** One `client.query()` call that runs metadata filtering → vector search → BM25 keyword search → graph traversal → ranking.

### Documentation links

The notebook surfaces two links students can follow for deeper reading:

- [HydraDB Architecture essentials](https://docs.hydradb.com/essentials/architecture)
- [HydraDB Query API reference](https://docs.hydradb.com/essentials/v2/query)

---

## Mermaid workflow diagrams

### Knowledge vs Memory decision tree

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

### Multi-tenancy layouts: B2B vs B2C

```mermaid
flowchart LR
    subgraph B2B [B2B one database per customer]
        subgraph CA [customer_a database]
            CA1[engineering collection]
            CA2[sales collection]
        end
        subgraph CB [customer_b database]
            CB1[engineering collection]
            CB2[sales collection]
        end
    end
    CA -.->|strict isolation| CB

    subgraph B2C [B2C one organization database]
        subgraph AC [acme_corp database]
            U1[user_alice collection]
            U2[user_bob collection]
        end
    end
```

### Query pipeline stages

The notebook renders this pipeline with a `mermaid(...)` call after the first bare query:

```mermaid
flowchart LR
    A[Metadata filter] --> B[Vector search]
    B --> C[BM25 keyword search]
    C --> D[Graph traversal]
    D --> E[Ranking & synthesis]
```

### Detailed B2B tenancy diagram

```mermaid
flowchart LR
    subgraph HydraDB_Cloud
        DB1[(customer_a_db)]
        DB2[(customer_b_db)]
    end
    C1[Customer A] --> DB1
    C2[Customer B] --> DB2
    DB1 --> E1[engineering collection]
    DB1 --> S1[sales collection]
    DB2 --> E2[engineering collection]
    DB2 --> S2[sales collection]
```

### Detailed B2C tenancy diagram

```mermaid
flowchart LR
    subgraph HydraDB_Cloud
        DB[(acme_corp_db)]
    end
    APP[Acme Corp App] --> DB
    DB --> U1[user_alice collection]
    DB --> U2[user_bob collection]
    DB --> U3[user_carol collection]
```

---

## Code walkthrough

### Setup / imports

```python
import os
import sys
from pathlib import Path

# Make src/ importable from the notebook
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

client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
print("Clients ready")
```

**Talking points:**
- Highlight the two different clients: `HydraDB` owns context/retrieval; `OpenAI` is for generation later in the course.
- `load_dotenv(override=True)` matters if students re-run cells — it ensures `.env` values win over already-set environment variables.

**Anticipated student question:** Why do we add `src/` to `sys.path`?  
**Answer:** The notebook lives at the repo root, and the course helpers are under `src/`. Adding `src/` lets Python find `hydradb_helpers`, `hydradb_retriever`, and `notebook_utils` in later notebooks.

### Rich printing helpers

The notebook now uses helpers from `src.notebook_utils` to format output. The first call after setup is:

```python
from src.notebook_utils import print_title, print_info

print_title("Video 2 — Core Concepts: The 5 Primitives", "Theory notebook • Building a vocabulary for HydraDB primitives")
print_info("This notebook explains HydraDB's five primitives and shows the shape of a real query response.")
```

Later cells also import `print_table`, `print_json`, `print_section`, and `mermaid` from the same module.

**Talking points:**
- These helpers are only for presentation; they do not change what HydraDB returns.
- Point students to `src/notebook_utils.py` if they want to reuse the formatting in their own projects.

### Core operation: a bare query call

```python
# This call can run against an empty database; it just shows the API shape.
result = client.query(
    database="udemy_intro_db",
    query="What are the five primitives of HydraDB?",
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
    graph_context=True,
    metadata_filters={},
)

from src.notebook_utils import print_json

print_json(result.data, title="Raw HydraDB query response shape")
```

**Talking points:**
- This call is deliberately run against an empty database; it is only meant to show the API shape and the response structure.
- Walk through each parameter:
  - `type="knowledge"` searches shared docs.
  - `query_by="hybrid"` runs both vector and BM25.
  - `mode="thinking"` trades latency for deeper ranking; `"fast"` is the opposite.
  - `graph_context=True` includes auto-extracted relationships.
  - `metadata_filters={}` means no deterministic scoping yet.
- Mention that a later notebook will show `context.ingest(...)` and status polling: `databases.create` → `databases.status` → `context.ingest` → `context.status` → query.

**Anticipated student question:** What happens if I query an empty database?  
**Answer:** The call returns successfully but `result.data` will contain no chunks. That is normal here — the goal is learning the API surface, not getting an answer yet.

### Core operation: formatting results for an LLM

```python
from hydradb_helpers import build_context_string

context_string = build_context_string(result.data)
# Then pass context_string into an LLM prompt
```

**Talking points:**
- HydraDB returns structured results. Turning them into a single clean string keeps prompts tidy.
- The helper is `hydradb_helpers.build_string` in some SDKs; the course uses `build_context_string`. Both do the same job: chunk text + metadata → LLM-ready context.
- For LangChain users, `src/hydradb_retriever.HydraDBRetriever` wraps `client.query` and returns `Document` objects directly.

### Reference table: Knowledge vs Memories

The notebook renders this table with `print_table(...)` from `src.notebook_utils`:

```python
from src.notebook_utils import print_table

print_table(
    title="Knowledge vs Memories",
    columns=["Dimension", "Knowledge", "Memories"],
    rows=[
        ["Content type", "Docs, PDFs, Slack, Notion, emails", "Preferences, conversation history, inferred traits"],
        ["Scope", "Database-wide", "Per collection / user"],
        ["Mutability", "Stable reference", "Compounds over time"],
        ['Query `type`', '"knowledge"', '"memory"'],
        ["`infer` flag", "N/A", "`true` = derive insight; `false` = store verbatim"],
    ],
)
```

**Talking points:**
- If a student wants to store “our refund policy,” that is Knowledge.
- If a student wants to store “Alice prefers concise answers,” that is Memory — likely with `infer=true` if it is inferred from chat logs, or `infer=false` if Alice explicitly stated it.

### Query configuration mini-scenarios

A new table in the notebook maps common use cases to `type`, `query_by`, and `mode`:

```python
from src.notebook_utils import print_table, print_info

print_table(
    title="Query configuration for common use cases",
    columns=["Scenario", "type", "query_by", "mode", "Rationale"],
    rows=[
        ["Quick FAQ lookup", "knowledge", "hybrid", "fast", "Fast, factual retrieval from docs"],
        ["Deep technical reasoning", "knowledge", "hybrid", "thinking", "Higher-quality ranking + graph context"],
        ["Personalized recommendation", "memory", "hybrid", "fast", "Recall user preferences quickly"],
    ],
)

print_info("Try changing `type`, `query_by`, and `mode` in the query cell above to see how the response changes.")
```

**Talking points:**
- `"fast"` vs `"thinking"` is the latency/quality dial. For a quick FAQ, use `"fast"`; for multi-hop reasoning, use `"thinking"`.
- `"hybrid"` is the safest default because it combines vector semantics with BM25 exact matching.
- Memory queries are useful only when a `collection` (usually a user) has been populated first.

---

## Interactive moments

### Pause point 1

**Question:** Before running the query cell, ask: *“We are querying an empty database with `type="knowledge"`. Do you expect an error, an empty list, or a hallucinated answer?”*

### Live-coding prompt 1

**Idea:** Change the query to search memory instead: `type="memory"`, `collection="user_alice"`. Ask students what must have happened first for this to return anything. Then show that the database is empty, so nothing is returned.

### Pause point 2 (new)

**Question:** After showing the query-configuration table, ask: *“You need to answer a deep technical question that requires cross-referencing several docs. Which `mode` should you pick, and why?”*  
**Expected answer:** `mode="thinking"` because it prioritizes ranking quality and graph context over speed.

### Live-coding prompt 2 (new)

**Idea:** Have students modify the bare `client.query(...)` cell to use `mode="fast"` and `query_by="vector"`, then re-run it against the empty database. Discuss what changes in the response (it remains empty, but the API shape is the same) and what the trade-offs would be with real data.

### Discussion question 1

*You are building a SaaS helpdesk. Should you create one database per customer with collections per department, or one organization database with collections per end-user? What changes the answer?*

### Discussion question 2

*When would you use `type="all"` instead of choosing knowledge or memory? What is the risk if a student always uses `"all"`?*

### Discussion question 3 (new)

*A teammate says, “We should always use `mode="thinking"` and `query_by="hybrid"` because they give the best results.” What is wrong with that advice?*

---

## Common pitfalls & misconceptions

1. **“Memories are just small knowledge chunks.”** — Catch it by asking what `type` and `collection` the memory was ingested into. Correct it by returning to the decision tree: if it is user-specific, it is memory, and it must be queried with the same `collection`.
2. **Expecting a query against an empty database to fail or produce data.** — Run the cell live, show the successful response with `.data` empty, and explain that the query endpoint validates parameters and returns whatever matches (here, nothing).
3. **Forgetting that `query_by="hybrid"` includes keyword search, not only vectors.** — Ask students what happens to rare product SKU codes or exact names in pure vector search, then explain that BM25 is the keyword safety net.
4. **Always defaulting to `mode="thinking"` regardless of latency needs.** — Use the mini-scenarios table to show that `"fast"` is the right choice for quick FAQ lookups and memory recall, while `"thinking"` is reserved for deep reasoning.
5. **Believing the rich-printing helpers change HydraDB behavior.** — Remind students that `print_table`, `print_json`, and `mermaid` only format output; the underlying `client.query(...)` call is unchanged.

---

## Wrap-up & next steps

- **What we built:** A working vocabulary. Students now know the five primitives, can decide whether a piece of context is Knowledge or Memory, can sketch B2B vs B2C layouts using `customer_a`/`customer_b`/`acme_corp` and collections like `engineering`, `sales`, `user_alice`, and `user_bob`, and can read a `client.query(...)` call end to end. They can also choose `type`, `query_by`, and `mode` for common scenarios.
- **Key takeaway:** One query endpoint orchestrates metadata filtering, vector search, BM25, graph traversal, and ranking — but only if you point it at the right primitive (`type`) and the right scope (`database`/`collection`).
- **Next notebook:** `03_first_rag_pipeline.ipynb` — the first full ingestion → query → LLM answer pipeline.
