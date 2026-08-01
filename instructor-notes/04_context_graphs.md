# Instructor Notes: 04 — Context Graphs: Relationship-Aware Retrieval

## Overview

- **Notebook:** `04_context_graphs.ipynb`
- **Video topic:** Use HydraDB's auto-extracted relationship graph to answer multi-hop questions that pure vector search misses.
- **Teaching time:** 25–30 minutes
- **Type:** Hands-on
- **Prerequisites:**
  - Completed notebooks 01–03 (HydraDB client, ingestion loop, querying with hybrid search).
  - Familiarity with `client.query()` parameters: `type`, `query_by`, `mode`.
  - Optional but helpful: Section 26 of the course (Neo4j / knowledge graphs).
- **Course connection:** This is the fourth notebook. It transitions students from "find the right chunk" to "follow the relationships inside the corpus." It sets up notebook 05, where those relationships are personalized with per-user memories.
- **HydraDB docs:** 📚 [Context Graphs](https://docs.hydradb.com/essentials/context-graphs)

### Learning objectives

By the end of this session students should be able to:

1. Explain when `graph_context=True` adds value over vector/keyword search alone.
2. Create a database, ingest unstructured engineering notes, and query them with graph traversal enabled.
3. Inspect `query_paths`, `chunk_relations`, and `chunk_id_to_group_ids` to understand how HydraDB connected the answer.
4. Format graph paths as human-readable triplets and build an LLM-ready context string.
5. Decide whether to enable graph context based on latency and question type.

---

## Conceptual narrative

### The “why”

Imagine reading a 200-page operations runbook. A student asks, *"What team owns the service that failed on 2026-07-15?"* A plain keyword search finds the incident report, but the report never mentions the owner. The ownership information lives three pages away in an org chart. A human reader naturally follows the link: incident → service → team. HydraDB's context graph does the same thing automatically.

This notebook ingests engineering notes that contain explicit ownership and dependency language. HydraDB extracts entity-relationship triplets at ingestion time. When `graph_context=True` is passed to `client.query()`, the pipeline traverses those relationships to answer multi-hop questions without writing Cypher or defining a schema.

This is the conceptual bridge back to Section 26. In Neo4j, you might write:

```cypher
MATCH (s:Service)<-[:OWNS]-(t:Team) WHERE s.status = 'failed' RETURN t
```

With HydraDB, the equivalent relationship is extracted automatically during ingestion and surfaced through a single `client.query()` call.

### Key definitions

- **Triplet:** a subject–predicate–object fact extracted from text, e.g. `[Auth Service] --DEPENDS_ON--> [Billing Sync Service]`.
- **Graph context:** the set of auto-extracted relationships HydraDB traverses when `graph_context=True`.
- **Multi-hop question:** a question whose answer requires connecting two or more facts that are not stated in the same chunk.
- **`query_paths`:** the relationship paths HydraDB followed to reach the answer.
- **`chunk_relations`:** the specific connections between returned chunks.
- **`chunk_id_to_group_ids`:** maps each returned chunk UUID to the relation groups it participates in.

---

## Mermaid workflow diagrams

### How graph traversal surfaces connected chunks

This is the diagram rendered in the notebook right after setup. It contrasts the retrieval pipeline with and without `graph_context=True`.

```mermaid
flowchart LR
    subgraph Ingestion
        A[Raw engineering notes] --> B[HydraDB extractors]
        B --> E[Entity graph]
    end

    subgraph Query
        Q[User question] --> V[Vector + BM25 retrieval]
        V --> G{graph_context=True?}
        G -->|Yes| T[Traverse entity graph]
        T --> C[Connected chunks]
        G -->|No| R[Return top-k chunks]
    end

    C --> Answer
    R --> Answer
```

### High-level architecture

```mermaid
flowchart LR
    subgraph Ingest
        A[engineering_notes folder] --> B[ingest_directory]
        B --> C[HydraDB chunk & embed]
        C --> D[Extract triplets]
        D --> E[Store graph]
    end
    subgraph Query
        F[What team owns the failed service?] --> G[client.query graph_context=True]
        G --> H[Vector + BM25 search]
        H --> I[Graph traversal]
        I --> J[Ranked chunks + paths]
    end
    E --> G
```

### Step-by-step data flow

```mermaid
flowchart LR
    Step1[Load env vars & clients] --> Step2[create_and_wait_for_database]
    Step2 --> Step3[Ingest engineering notes into udemy_demo_db]
    Step3 --> Step4[Query with graph_context=True]
    Step4 --> Step4a[print_query_result_summary]
    Step4a --> Step5[Inspect query_paths / chunk_relations / chunk_id_to_group_ids]
    Step5 --> Step6[Format triplets with print_table]
    Step4 --> Step7[build_context_string + Rich Panel]
    Step7 --> Step8[Worked examples loop]
    Step8 --> Step9[Latency trade-off with graph_context=False]
```

### Decision tree: when to use graph context

```mermaid
flowchart TD
    A[What does the question need?] --> B{Is it a relationship or multi-hop question?}
    B -->|Yes| C[Use graph_context=True]
    B -->|No| D{Is latency critical?}
    D -->|Yes| E[Use graph_context=False]
    D -->|No| F[Try graph_context=True anyway]
    C --> G[Inspect query_paths]
    E --> H[Pure vector / keyword answer]
```

---

## Code walkthrough

### Setup / imports

```python
import os
import sys
import time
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
    print_title,
    print_section,
    print_info,
    print_success,
    print_warning,
    print_table,
    print_json,
    print_query_result_summary,
    print_side_by_side,
)

client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
print_success("Clients ready — HydraDB + OpenAI")
```

**Talking points:**
- The `sys.path` trick is repeated from earlier notebooks so students can import helpers from `src/` without installing the local package.
- The notebook now imports `src.notebook_utils` for rich formatting (`print_section`, `print_table`, `print_json`, `print_query_result_summary`, etc.) and for rendering Mermaid diagrams via `mermaid(...)`.
- `time` is imported because the trade-off cell measures query latency with `time.perf_counter()`.
- Both API keys are required because later notebooks use the OpenAI client, but this notebook only queries HydraDB.

**Anticipated student question:** Why do we still load `OPENAI_API_KEY` if we don't call OpenAI here?  
**Answer:** The notebook keeps a uniform setup block across lessons. The next notebooks use the LLM client, so the key is validated early.

### Create database and ingest engineering notes

```python
from src.hydradb_helpers import create_and_wait_for_database, ingest_directory

print_section("Prepare database")
create_and_wait_for_database(client, database="udemy_demo_db")
print_success("Database ready")

print_section("Ingest engineering notes")
print_info(
    "Uploading notes that contain explicit ownership and dependency language "
    "so HydraDB can extract a traversable graph."
)

ingest_directory(
    client,
    database="udemy_demo_db",
    path=project_root / "data" / "knowledge" / "engineering_notes",
    type_="knowledge",
)
print_success("Engineering notes ingested")
```

**Talking points:**
- The notebook is self-contained: it creates `udemy_demo_db` idempotently before ingesting.
- `type_="knowledge"` stores these notes database-wide in `udemy_demo_db`, not in a per-user collection.
- Emphasize that the corpus is deliberately written with ownership and dependency language so the graph has edges to traverse.
- `ingest_directory` wraps the create → poll → ingest → poll loop shown in earlier notebooks.

**Anticipated student question:** Can I use a different folder or database name?  
**Answer:** Yes, but keep it consistent. If you change the database name here, change it in every `client.query()` call too.

### Deep-dive: the graph response structure

```python
from src.hydradb_helpers import pretty_print_graph_paths, build_context_string

question = "What team owns the service that failed on 2026-07-15?"
result = client.query(
    database="udemy_demo_db",
    query=question,
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
    graph_context=True,
)

print_query_result_summary(result, title="Query Result Summary")

# Convert to a plain dict for inspection
data = result.model_dump().get("data", {})
graph_context = data.get("graph_context") or {}

print_section("1. query_paths")
print_json(graph_context.get("query_paths", []), title="query_paths")

print_section("2. chunk_relations")
print_json(graph_context.get("chunk_relations", []), title="chunk_relations")

print_section("3. chunk_id_to_group_ids")
print_json(graph_context.get("chunk_id_to_group_ids", {}), title="chunk_id_to_group_ids")
```

**Talking points:**
- `mode="thinking"` gives the pipeline more budget to explore relationships.
- `graph_context=True` is the single flag that turns on relationship traversal.
- A graph query returns three inspectable structures: `query_paths`, `chunk_relations`, and `chunk_id_to_group_ids`.
- `print_query_result_summary` and `print_json` make the nested response readable in the notebook.
- This is the moment to contrast with the Neo4j Cypher students may have written in Section 26.

**Anticipated student question:** What if the answer is stated directly in one chunk?  
**Answer:** Graph context still works, but you may not see a long path. The real win is when the connection is implicit across chunks.

### Manual triplet formatting

```python
print_section("Graph paths formatted as triplets")

rows = []
for path_idx, path in enumerate(graph_context.get("query_paths", []), start=1):
    for triplet in path.get("triplets", []):
        src = (triplet.get("source") or {}).get("name", "")
        tgt = (triplet.get("target") or {}).get("name", "")
        relation = triplet.get("relation", {}) or {}
        pred = relation.get("canonical_predicate", "")
        rows.append([str(path_idx), f"[{src}] -> {pred} -> [{tgt}]"])

if rows:
    print_table("Triplet Paths", ["Path #", "Triplet"], rows)
else:
    print_warning("No query_paths returned for this question.")
```

**Talking points:**
- Each path is a list of triplets. Flattening them into `[Entity] -> PREDICATE -> [Entity]` makes the graph transparent to students.
- `print_table` renders the paths as a clean Rich table.
- If no paths are returned, `print_warning` flags that the answer relied on chunk retrieval alone.

### Build an LLM-ready context string

```python
from src.hydradb_helpers import build_context_string
from rich.console import Console
from rich.panel import Panel

console = Console()
context = build_context_string(result)

print_section("Context string for the LLM")
console.print(Panel(context, title="LLM Context", border_style="green"))
```

**Talking points:**
- `build_context_string(...)` packages chunks and their graph relations into one prompt-ready block.
- The Rich `Panel` visually separates the LLM context from the rest of the notebook output.
- This mirrors how the same context would be passed to an LLM in a later notebook.

### Worked examples: 3 multi-hop questions

```python
questions = [
    "What team owns the service that failed on 2026-07-15?",
    "Which team resolved the billing sync failure?",
    "What services depend on the Auth Service?",
]

for q in questions:
    print_section(f"Q: {q}")
    res = client.query(
        database="udemy_demo_db",
        query=q,
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        graph_context=True,
    )
    gc = res.model_dump().get("data", {}).get("graph_context") or {}
    query_paths = gc.get("query_paths", [])

    if not query_paths:
        print_info("No explicit graph paths returned; answer relies on chunk retrieval only.")
        continue

    rows = []
    for path_idx, path in enumerate(query_paths, start=1):
        chain = " → ".join(
            f"[{(t.get('source') or {}).get('name', '')}] -> "
            f"{(t.get('relation') or {}).get('canonical_predicate', '')} -> "
            f"[{(t.get('target') or {}).get('name', '')}]"
            for t in path.get("triplets", [])
        )
        rows.append([str(path_idx), chain])

    print_table(f"Graph paths for: {q}", ["Path", "Triplet chain"], rows)
```

**Talking points:**
- These three questions exercise ownership, resolution, and dependency relationships.
- Show how the same `graph_context=True` call returns different path shapes depending on the question.
- Emphasize that not every question produces explicit `query_paths`; that is itself a useful signal.

### Compare graph context on vs off

```python
trade_question = "What team owns the service that failed on 2026-07-15?"

print_section("Latency comparison")

# With graph context
t0 = time.perf_counter()
result_with_graph = client.query(
    database="udemy_demo_db",
    query=trade_question,
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
    graph_context=True,
)
latency_with = time.perf_counter() - t0
paths_with = len(
    (result_with_graph.model_dump().get("data", {}).get("graph_context") or {})
    .get("query_paths", [])
)

# Without graph context
t0 = time.perf_counter()
result_without_graph = client.query(
    database="udemy_demo_db",
    query=trade_question,
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
    graph_context=False,
)
latency_without = time.perf_counter() - t0
paths_without = len(
    (result_without_graph.model_dump().get("data", {}).get("graph_context") or {})
    .get("query_paths", [])
)

print_table(
    "graph_context trade-off",
    ["Setting", "Latency (s)", "Graph paths"],
    [
        ["graph_context=True", f"{latency_with:.3f}", str(paths_with)],
        ["graph_context=False", f"{latency_without:.3f}", str(paths_without)],
    ],
)

print_info(
    "graph_context=True adds a graph-traversal step. Use it when relationships matter; "
    "disable it when you only need top-k semantic matches."
)
```

**Talking points:**
- Run the comparison side by side. Without graph context, the top chunks often describe the failure but omit ownership.
- The notebook now measures latency with `time.perf_counter()` and renders the comparison as a Rich table.
- Use this to justify the small latency cost of `graph_context=True` for relational questions.

---

## Interactive moments

### Pause point 1
**Question:** Before running the graph query, ask students to predict whether `graph_context=False` will return the owning team. Have them raise hands or post in chat.

### Pause point 2
**Question:** After inspecting `query_paths`, `chunk_relations`, and `chunk_id_to_group_ids`, ask students which structure they would check first to verify *why* HydraDB returned a particular chunk.

### Live-coding prompt 1
**Idea:** Change the question to *"Which service depends on the service that failed?"* and run it live with `graph_context=True`. Show how the path changes from ownership to dependency.

### Live-coding prompt 2
**Idea:** Pick one of the three worked-example questions and change the entity (e.g., *"What services depend on the Billing Sync Service?"*). Ask students to predict the triplet chain before executing the cell.

### Discussion question 1
**Open-ended:** In what production scenarios would you *not* want graph context? (e.g. simple FAQ, latency-sensitive chat, very large corpora where traversal cost dominates)

### Discussion question 2
**Open-ended:** How does HydraDB's automatic triplet extraction change the trade-off between "schema-first" knowledge graphs (Neo4j) and "schema-later" retrieval systems?

---

## Common pitfalls & misconceptions

1. **"Graph context is always better."** — It adds latency and can over-connect unrelated chunks. Catch it by running the on/off comparison and measuring whether the answer actually improves.
2. **"The graph only exists if I manually create relationships."** — HydraDB extracts triplets automatically at ingestion. Correct this by showing the `query_paths` returned from a raw-text ingestion.
3. **"Empty `query_paths` means the query failed."** — An empty path list simply means HydraDB answered from chunk retrieval alone. Use `print_info`/`print_warning` to surface this and discuss when it is acceptable.
4. **"`chunk_relations` and `query_paths` are the same thing."** — `query_paths` shows the reasoning chain for the answer; `chunk_relations` shows the relations attached to returned chunks. Clarify with the deep-dive printout.

---

## Wrap-up & next steps

- **What we built:** We created `udemy_demo_db`, ingested engineering notes, ran relational queries with `graph_context=True`, inspected `query_paths` / `chunk_relations` / `chunk_id_to_group_ids`, formatted triplets, built an LLM-ready context string, and compared latency with `graph_context=False`. Students saw how implicit connections across chunks become explicit, answerable paths.
- **Key takeaway:** For multi-hop or relationship questions, flip one flag — `graph_context=True` — and let HydraDB traverse the relationships it extracted at ingestion time. Inspect the graph structures to verify the reasoning.
- **Next notebook:** [05 — Personalized RAG with Memories](05_personalized_rag_memories.md) adds per-collection/user memories to the retrieval pipeline.
