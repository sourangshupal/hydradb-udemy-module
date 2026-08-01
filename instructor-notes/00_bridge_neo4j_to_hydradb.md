# Instructor Notes: 00 — Bridge: Better Alternatives to Neo4j, Introducing HydraDB

## Overview

- **Notebook:** `notebooks/00_bridge_neo4j_to_hydradb.ipynb`
- **Video topic:** A conceptual bridge from Section 26 (Neo4j/Cypher) to the HydraDB module.
- **Teaching time:** 15–20 minutes
- **Type:** Theory + preview / optional live demo
- **Prerequisites:** Students have completed Section 26 (Neo4j setup, Cypher, manual graph construction) and have a working Python environment with `HYDRA_DB_API_KEY` and `OPENAI_API_KEY` in `.env`.
- **Course connection:** This notebook is inserted immediately after Section 26. It answers the question, "We just built knowledge graphs by hand — what if a database could do most of that for us?" It tees up the dedicated HydraDB module (`01` through `08`) without requiring students to write a full pipeline yet.
- **HydraDB docs:** This notebook follows the HydraDB v2 introduction at https://docs.hydradb.com/get-started/v2/introduction.

### Learning objectives

By the end of this session students should be able to:

1. Compare manual Neo4j/Cypher workflows with HydraDB's automatic extraction and unified query model.
2. Identify the five HydraDB primitives (Knowledge, Memories, Databases, Collections, Metadata) and how they relate to the Neo4j concepts they already know.
3. Execute HydraDB queries that combine hybrid search and graph context, and read the resulting graph paths.
4. Decide when to enable `graph_context=True` versus leaving it off based on latency and the relational nature of the question.

---

## Conceptual narrative

### The "why"

In Section 26 students parsed PDFs, wrote `CREATE` and `MATCH` statements, and wired a separate vector store if they wanted semantic search. That works, but it forces them to be graph architects before they can answer a single multi-hop question.

Use a real-world analogy: building a restaurant menu. The Neo4j approach is like requiring the chef to hand-write every ingredient relationship card (`Tomato` → `USED_IN` → `Marinara`) before taking an order. HydraDB is like giving the kitchen a scanner: you hand it the recipes, it extracts the relationships, and when a customer asks, "Which dishes can I eat if I'm allergic to nuts?" the system already knows the answer paths.

This lesson is deliberately lighter on code. The goal is to reset expectations: students are not "starting over" from Neo4j, they are upgrading from a manual assembly kit to an integrated context engine. The same graph-thinking skills apply — entities, relationships, traversal — but HydraDB owns the mechanical extraction and ranking.

### Key definitions

- **Knowledge:** Database-wide shared context such as product docs, PDFs, and exports. In this notebook it is the engineering notes stored under `data/knowledge/engineering_notes`.
- **Memories:** Per-collection or per-user context such as preferences and conversation history. Not used in this notebook, but introduced here so students recognize the vocabulary.
- **Databases & Collections:** A `database` is an isolated workspace. A `collection` partitions a database, typically by user, team, or customer. This demo uses a single database named `neo4j_bridge_demo` with no collection.
- **Query pipeline:** A single `client.query(...)` call that runs metadata filtering, vector search, BM25 keyword search, graph traversal, and ranking.
- **Graph context:** Auto-extracted entity-relationship triplets returned alongside chunks. Enable it with `graph_context=True`.
- **Hybrid search:** The `query_by="hybrid"` setting that asks HydraDB to combine semantic (vector) and keyword (BM25) signals.

---

## Mermaid workflow diagrams

### From a multi-system stack to one context API

This is the diagram rendered in the notebook by the first `mermaid(...)` call.

```mermaid
graph TB
    subgraph Before["Before HydraDB: Neo4j + separate search"]
        docs1[PDFs, runbooks, postmortems]
        docs1 -->|manual parsing & embedding| vec1[(Vector database)]
        docs1 -->|hand-written Cypher| neo1[(Neo4j)]
        q1[Natural-language question]
        q1 -->|stitch results in code| app1[Application glue code]
        app1 --> vec1
        app1 --> neo1
    end
    subgraph After["After HydraDB: one context layer"]
        docs2[PDFs, runbooks, postmortems]
        docs2 -->|ingest| hydra[(HydraDB)]
        q2[Natural-language question]
        q2 -->|client.query graph_context=True| hydra
    end
```

**Talking points:**
- The "Before" side is exactly what students built in Section 26: one system for the graph, another for vectors, and application code stitching them together.
- The "After" side collapses that into a single ingest → query loop.

### High-level architecture

```mermaid
flowchart LR
    subgraph Neo4j_manual[Neo4j manual workflow]
        A[Parse PDF] --> B[Write Cypher]
        B --> C[Load into graph]
        C --> D[Add vector DB for semantics]
        D --> E[MATCH ... RETURN]
    end

    subgraph HydraDB_auto[HydraDB unified workflow]
        F[Ingest PDF] --> G[Auto-extract graph]
        G --> H[Build vector + BM25 indexes]
        H --> I[client.query graph_context=True]
    end

    Neo4j_manual -.->|simpler, fewer moving parts| HydraDB_auto
```

### Step-by-step data flow

```mermaid
flowchart TB
    A[Create database neo4j_bridge_demo] --> B{infra ready?}
    B -->|poll databases.status| C[Ingest engineering_notes/]
    C --> D{indexing completed?}
    D -->|poll context.status| E[Ask multi-hop question]
    E --> F[client.query type=knowledge query_by=hybrid graph_context=True]
    F --> G[pretty_print_graph_paths]
    G --> H[See entity paths and connected chunks]
```

### When to reach for graph context

```mermaid
flowchart TD
    A[Student question] --> B{Is it relational / multi-hop?}
    B -->|Yes| C[Use graph_context=True]
    B -->|No| D[Skip graph context for lower latency]
    C --> E[Example: What team owns the failed service?]
    D --> F[Example: What is the refund policy?]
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
print_success("HydraDB and OpenAI clients ready")
```

**Talking points:**
- Emphasize the `.env` workflow: copy `.env.example`, paste keys, restart the kernel. The notebook refuses to run without them.
- The new `src.notebook_utils` imports give the notebook a polished, readable output style. Students do not need to memorize them; they are provided so the notebooks stay visually consistent.
- `openai_client` is imported but not used in this notebook; it is there to foreshadow later lessons that generate answers from retrieved context.

**Anticipated student question:** Can I use HydraDB without OpenAI?  
**Answer:** For queries, yes — retrieval is handled by HydraDB. OpenAI is only needed when you want an LLM to synthesize an answer from the retrieved context, which we do in later notebooks.

### Create the database and ingest engineering notes

```python
from src.hydradb_helpers import create_and_wait_for_database, ingest_directory

print_section("Step 1: create the demo database")
create_and_wait_for_database(client, "neo4j_bridge_demo")
print_success('Database "neo4j_bridge_demo" is ready')

print_section("Step 2: ingest engineering runbooks and postmortems")
data_path = project_root / "data" / "knowledge" / "engineering_notes"
print_info(f"Ingesting files from: {data_path}")
ingest_directory(
    client,
    database="neo4j_bridge_demo",
    path=data_path,
    type_="knowledge",
)
print_success("Demo data ingested and indexed")
```

**Talking points:**
- `create_and_wait_for_database` wraps the SDK's `client.databases.create` and polls `client.databases.status` until the vector, graph, and scheduler subsystems are ready.
- `ingest_directory` bulk-uploads every file in `engineering_notes/` and polls `client.context.status` until indexing is `completed`.
- Mention the ingestion loop now because every subsequent notebook repeats it: create → poll → ingest → poll → query.
- The `print_section` / `print_info` / `print_success` calls are cosmetic, but they make the live demo easier to follow. Encourage students to read the helper source in `src/notebook_utils.py` later if they want similar formatting in their own projects.

**Anticipated student question:** What file types can I ingest?  
**Answer:** The helper supports `.pdf`, `.md`, `.txt`, and falls back to `application/octet-stream` for others. HydraDB handles parsing and chunking server-side.

### Worked example 1: ownership after an outage

```python
from src.hydradb_helpers import pretty_print_graph_paths

print_section("Worked example 1: ownership after an outage")
question = "What team owns the service that failed on 2026-07-15?"
print_info(f"Question: {question}")

result = client.query(
    database="neo4j_bridge_demo",
    query=question,
    type="knowledge",
    query_by="hybrid",
    graph_context=True,
)

print_query_result_summary(result, title="Query 1 result summary")
print_json(result.data.graph_context, title="Graph context returned by HydraDB")

print_section("Graph paths (formatted triplets)")
pretty_print_graph_paths(result)

print_section("Neo4j Cypher vs. HydraDB query")
cypher_query = """
MATCH (s:Service)<-[:OWNS]-(t:Team)
WHERE s.status = 'failed'
RETURN t.name
"""
hydra_query = """
client.query(
    database="neo4j_bridge_demo",
    query="What team owns the service that failed on 2026-07-15?",
    type="knowledge",
    query_by="hybrid",
    graph_context=True,
)
"""
print_side_by_side(cypher_query, hydra_query, left_title="Neo4j Cypher", right_title="HydraDB query")
```

**Talking points:**
- This is the punchline: a single query replaces parsing, schema design, Cypher writing, and a separate vector search.
- `type="knowledge"` scopes the search to the database-wide documents we just ingested.
- `query_by="hybrid"` blends keyword and vector signals so the exact date string and the semantic intent both contribute.
- `graph_context=True` asks HydraDB to traverse and return the entity relationships that connect the answer.
- `print_query_result_summary` and `print_json` show the raw structure without manual formatting; `pretty_print_graph_paths` converts it into readable triplets.
- The side-by-side comparison is the key conceptual bridge: students see their Cypher pattern mirrored in a one-line HydraDB call.

**Anticipated student question:** Do I lose control over the graph schema?  
**Answer:** HydraDB auto-extracts a schema, but you can steer results with metadata filters and, in advanced workflows, database metadata schemas. The trade-off is less upfront schema work for most RAG use cases.

### Worked example 2: reverse dependency lookup

```python
from src.notebook_utils import format_triplet

print_section("Worked example 2: reverse dependency lookup")
question2 = "Which service depends on the Auth Service?"
print_info(f"Question: {question2}")

result2 = client.query(
    database="neo4j_bridge_demo",
    query=question2,
    type="knowledge",
    query_by="hybrid",
    graph_context=True,
)

print_query_result_summary(result2, title="Query 2 result summary")

# Extract triplets for a rich table
rows = []
for path in result2.data.graph_context.query_paths:
    for triplet in path.triplets:
        src = triplet.source['name']
        tgt = triplet.target['name']
        pred = triplet.relation['canonical_predicate']
        rows.append([src, pred, tgt, format_triplet(src, pred, tgt)])
print_table("Dependency triplets", ["Source", "Relation", "Target", "Formatted"], rows)

print_json(result2.data.graph_context, title="Raw graph context")
```

**Talking points:**
- Graph traversal is not limited to following ownership forward. This example asks "who depends on X" — a reverse lookup that would require a more careful Cypher pattern in Neo4j.
- `format_triplet` is a small helper that turns `(source, relation, target)` into a readable string. `print_table` renders the extracted rows as a Rich table.
- Use this example to show that the same `client.query(..., graph_context=True)` call handles both forward and reverse relational questions.

### Worked example 3: with and without graph context

```python
print_section("Worked example 3: graph_context flag")
question3 = "What caused the Notification Service failure?"
print_info(f"Question: {question3}")

result_with_graph = client.query(
    database="neo4j_bridge_demo",
    query=question3,
    type="knowledge",
    query_by="hybrid",
    graph_context=True,
)
result_no_graph = client.query(
    database="neo4j_bridge_demo",
    query=question3,
    type="knowledge",
    query_by="hybrid",
    graph_context=False,
)

def _count_paths(r):
    gc = r.data.graph_context
    if gc is None:
        return 0
    return len(gc.query_paths)

left = f"Chunks: {len(result_no_graph.data.chunks)}\nGraph paths: {_count_paths(result_no_graph)}"
right = f"Chunks: {len(result_with_graph.data.chunks)}\nGraph paths: {_count_paths(result_with_graph)}"
print_side_by_side(left, right, left_title="graph_context=False", right_title="graph_context=True")

print_success("With graph_context=True, HydraDB follows relationships between chunks and returns explicit entity paths.")
```

**Talking points:**
- The only difference between the two calls is `graph_context=True/False`. Everything else stays the same, which makes the trade-off easy to demonstrate.
- With graph context off, students still get relevant chunks; with it on, they also get explicit entity paths that explain *how* the answer is connected.
- This is the empirical foundation for the "when to reach for graph context" decision tree.

---

## Interactive moments

### Pause point 1: predict before the first query

**Question:** Look at the four engineering notes in `data/knowledge/engineering_notes/`. Before running the query, predict what the graph path will look like for "What team owns the service that failed on 2026-07-15?" Will it be a single triplet or a chain of two or more?  
**Expected observation:** It is likely multi-hop because the question asks for a team that owns a service with a specific failure property. Expect something like `[Team] -> OWNS -> [Service]` plus evidence connecting the service to the failure date.

### Pause point 2: predict the reverse dependency

**Question:** For "Which service depends on the Auth Service?", predict the answer and the triplet direction before running the cell.  
**Expected observation:** Students should articulate that the answer is a service that has a `DEPENDS_ON` (or similar) edge pointing *toward* the Auth Service, not away from it.

### Pause point 3: compare the two flags

**Question:** Before running worked example 3, predict which call will return more chunks and which will return graph paths.  
**Expected observation:** Both calls may return similar chunks, but only `graph_context=True` returns graph paths. Discuss whether the extra latency is worth it for this particular question.

### Live-coding prompt 1

**Idea:** Change the question to a simple factual lookup such as "What is the engineering runbook format?" and toggle `graph_context=True` and `graph_context=False`. Use `print_side_by_side` to compare latency and result richness.

### Live-coding prompt 2

**Idea:** Ask a follow-up dependency question such as "Which services depend on the Notification Service?" and use `print_table` to render the triplets. Compare the table output to `pretty_print_graph_paths`.

### Discussion question 1

**Question:** In what situations would you still prefer hand-written Cypher over HydraDB's automatic extraction?  
**Guide toward:** Highly regulated schemas, explicit compliance requirements, or legacy Neo4j investments where migration cost exceeds benefit.

### Discussion question 2

**Question:** The notebook says HydraDB unifies five primitives. Which one is doing the most work during the query cells we just ran?  
**Guide toward:** All five participate, but Knowledge, Databases, and Metadata are active here; Memories and Collections become central in later notebooks.

---

## Common pitfalls & misconceptions

1. **"HydraDB replaces everything I learned about Neo4j."** — Re-frame it: HydraDB automates extraction and retrieval, but the mental model of nodes, relationships, and traversal is still valuable. Encourage students to think of it as "Neo4j concepts with less boilerplate."
2. **"If I set `graph_context=True`, every query becomes better."** — Catch this by showing worked example 3. Graph context adds latency and is most useful for relational or multi-hop questions; simple factual lookups often do not need it.
3. **"The database is ready as soon as `create` returns."** — Emphasize polling. If a student skips `create_and_wait_for_database`, the first ingest call may fail or return stale results because the vector store and graph backend are still provisioning.
4. **"The graph path direction is obvious."** — Worked example 2 is designed to surface this. In an automatically extracted graph, the same question can be asked forward or backward, and students should verify the source/target direction in the returned triplets rather than assuming.

---

## Wrap-up & next steps

- **What we built:** We created a throwaway HydraDB database named `neo4j_bridge_demo`, ingested the engineering notes from `data/knowledge/engineering_notes`, and explored three worked examples: ownership after an outage, reverse dependency lookup, and a side-by-side comparison of `graph_context=True/False`.
- **Key takeaway:** HydraDB keeps the graph-thinking students learned in Section 26 but removes the mechanical parsing, schema wiring, and separate vector store. The same `client.query(...)` call answers forward, reverse, and factual questions depending on the parameters.
- **Next notebook:** [`01_introduction_to_hydradb.ipynb`](./01_introduction_to_hydradb.md) — set up the client, create a first persistent database, and explore why "similarity is not relevance."
