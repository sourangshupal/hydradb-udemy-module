# Instructor Notes: Building Your First RAG Pipeline with HydraDB

## Overview

- **Notebook:** `notebooks/03_first_rag_pipeline.ipynb`
- **Video topic:** Build an end-to-end ingest → query → answer pipeline using HydraDB's unified retrieval API.
- **Teaching time:** 30–35 minutes
- **Type:** Hands-on
- **Prerequisites:**
  - A working `.env` file with `HYDRA_DB_API_KEY` and `OPENAI_API_KEY`.
  - Familiarity with Python, environment variables, and basic LLM prompting.
  - Completion of Notebooks 01 and 02 (HydraDB introduction and the five primitives).
- **Course connection:** This notebook turns the concepts from Notebooks 01–02 into a working RAG system. It bridges the theory of the five primitives to the first practical query, setting up Notebook 04 (context graphs) and Notebook 05 (personalized memories).
- **HydraDB docs for this lesson:** [API Results](https://docs.hydradb.com/essentials/v2/api-results)

### Learning objectives

By the end of this session students should be able to:

1. Create a HydraDB database and ingest product documentation into the `knowledge` primitive.
2. Run a single `client.query()` call that performs hybrid retrieval (vector + BM25) in `thinking` mode.
3. Format HydraDB results into LLM-ready context and generate a grounded answer with an external LLM.
4. Explain the difference between the traditional RAG stack and HydraDB's `ingest → query` model.
5. Inspect a query response with rich formatting and tune `max_results` to control context depth, latency, and token cost.

---

## Conceptual narrative

### The “why”

Most students have seen a RAG pipeline before, even if they didn't call it that: you load documents, split them into chunks, embed them, store them in a vector database, and write retrieval logic on top. In practice, that means stitching together four or five different tools and hoping their chunk sizes, embedding models, and index settings all agree. When something breaks, you debug the loader, the splitter, the embedder, and the retriever—each with its own API.

HydraDB collapses that stack. Think of it like the difference between assembling a car engine from parts and turning the key in a rental: the engine still does all the same work, but you don't have to tune the carburetor to drive across town. In this notebook, students upload product docs, wait for indexing, and then ask questions. The parsing, chunking, embedding, and retrieval happen behind one `client.query()` call.

This lesson is the first time students see the full loop: create a database (`udemy_demo_db`), ingest knowledge, poll for readiness, query, and synthesize an answer. Emphasize that they are not just calling an API; they are replacing an entire RAG toolchain with a single context layer.

### Side-by-side: traditional RAG vs HydraDB

A traditional pipeline looks like:

1. Load files (PDF, Markdown, TXT)
2. Split into overlapping chunks
3. Embed every chunk with an embedding model
4. Store vectors in a vector DB (FAISS, Pinecone, etc.)
5. Reconstruct context and feed the LLM

With HydraDB the same flow is:

1. Call `ingest_directory()` — parsing, chunking, embedding, and indexing happen server-side.
2. Call `client.query()` and `build_context_string()`.
3. Feed the context to the LLM.

The notebook prints these two lists side-by-side. Use that visual to make the abstraction concrete: HydraDB is not doing less work; it is doing the plumbing so the student can focus on the question and the answer.

### Key definitions

- **Knowledge:** Database-wide reference material—docs, PDFs, exports—that every query against the database can see. Queried with `type="knowledge"`.
- **Memory:** Per-collection or per-user context such as preferences, conversation history, and inferred traits. Queried with `type="memory"`. (This notebook focuses on knowledge; memories return in Notebook 05.)
- **Database:** An isolated workspace in HydraDB. A notebook usually creates one demo database (here, `udemy_demo_db`).
- **Collection:** A logical partition inside a database, typically scoped to a user or team. Not required for knowledge ingestion, but essential for memory ingestion.
- **Query pipeline:** A single `client.query()` call that runs metadata filtering, vector search, BM25 keyword search, graph traversal, and ranking.
- **`query_by`:** `"hybrid"` runs vector + keyword search together; `"text"` runs keyword search only.
- **`mode`:** `"thinking"` spends more time on deeper retrieval; `"fast"` trades depth for latency.
- **`max_results`:** The number of top chunks returned. More chunks give richer context but increase latency and token cost.
- **`build_context_string`:** A course helper that flattens a HydraDB result (chunks, graph paths, and extra context) into one string ready for an LLM prompt.
- **`notebook_utils`:** Course helpers that render titled sections, info/success/warning panels, tables, JSON, query summaries, and Mermaid diagrams in the notebook. They make output readable for students but are not required for production.

---

## Mermaid workflow diagrams

### Notebook pipeline overview

```mermaid
flowchart LR
    A[Create Database] --> B[Ingest Documents]
    B --> C[Poll until indexed]
    C --> D[Query HydraDB]
    D --> E[Build context string]
    E --> F[LLM answer]
```

### High-level architecture

```mermaid
flowchart LR
    A[Product docs in data/knowledge/product_docs] --> B[ingest_directory]
    B --> C[databases.status poll]
    C --> D[Indexed knowledge in udemy_demo_db]
    D --> E[client.query type=knowledge query_by=hybrid mode=thinking]
    E --> F[build_context_string]
    F --> G[OpenAI chat completion]
    G --> H[Grounded answer]
```

### Step-by-step data flow

```mermaid
sequenceDiagram
    participant S as Student notebook
    participant H as HydraDB
    participant O as OpenAI
    S->>H: create_and_wait_for_database("udemy_demo_db")
    loop until infra ready
        H-->>S: scheduler / graph / vectorstore status
    end
    S->>H: context.ingest(product docs, type=knowledge)
    loop until completed
        S->>H: context.status(ids)
        H-->>S: indexing_status
    end
    S->>H: query("Which team owns the Billing Sync Service?")
    H-->>S: ranked chunks + graph_context
    S->>S: build_context_string(result)
    S->>O: prompt with context
    O-->>S: answer grounded in retrieved chunks
```

### Knowledge vs memory decision tree

```mermaid
flowchart TD
    A[What are you storing?] --> B{Is it user-specific?}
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

```python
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
from rich.panel import Panel
from rich.text import Text
from rich.console import Console

console = Console()

print_title(
    'First RAG Pipeline with HydraDB',
    subtitle='From raw documents to a grounded LLM answer in one pipeline',
)
print_info(
    'This notebook creates a HydraDB database, ingests product docs, queries them, '
    'and feeds the retrieved context to an OpenAI model. All paths are relative to project_root.'
)
```

**Talking points:**
- `sys.path.insert` lets the notebook import helpers from `src/` without installing the course package. This is a notebook convenience, not a production pattern.
- `load_dotenv(override=True)` ensures notebook values win over pre-existing shell variables, which reduces "it worked in my terminal" confusion.
- Both API keys are required because HydraDB handles retrieval and OpenAI handles final answer generation.
- The `notebook_utils` helpers are only for display; the underlying HydraDB calls work without them.

**Anticipated student question:** Why do we need two clients?  
**Answer:** HydraDB is the retrieval layer; OpenAI is the generation layer. HydraDB finds the relevant context, then OpenAI turns that context into a natural-language answer.

### Create the demo database

```python
from src.hydradb_helpers import create_and_wait_for_database

create_and_wait_for_database(client, "udemy_demo_db")
print("Database ready")
```

```python
print_success('Database udemy_demo_db is ready for ingestion.')
print_info('create_and_wait_for_database polls scheduler, graph, and vector stores until they report healthy.')
```

**Talking points:**
- `create_and_wait_for_database` wraps `databases.create` plus a `databases.status` polling loop. It blocks until the scheduler, graph service, and both vector stores are ready.
- If the database already exists, the helper catches `ConflictError` and continues polling. This makes the notebook idempotent.
- The database name `udemy_demo_db` is arbitrary but reused throughout this notebook; tell students to keep it consistent.

**Anticipated student question:** Can I create the database once and reuse it across notebooks?  
**Answer:** Yes. The helper is idempotent, so rerunning it is safe. Reusing the same database is fine for demos; in production you would scope databases per environment or per customer.

### Ingest product documentation

```python
from pathlib import Path
from src.hydradb_helpers import ingest_directory

ids = ingest_directory(
    client,
    database="udemy_demo_db",
    path=project_root / "data" / "knowledge" / "product_docs",
    type_="knowledge",
)
print("Ingested IDs:", ids)
```

```python
print_success(f'Ingested {len(ids)} product-doc files.')
print_table('Ingested documents', ['Document ID'], [[i] for i in ids])
print_warning('Note: infer=True is the default for knowledge ingestion, so HydraDB auto-extracts entities and relationships.')
```

**Talking points:**
- `ingest_directory` walks `data/knowledge/product_docs`, opens every matching file, and passes file tuples to `context.ingest` with `type="knowledge"`.
- The helper sets content types for `.pdf`, `.md`, and `.txt`; everything else falls back to `application/octet-stream`.
- It polls `context.status` until every returned source id reports `indexing_status == "completed"`. Failed or errored statuses raise an exception immediately.
- For knowledge sources, no `collection` argument is needed because knowledge is database-wide.
- `infer=True` (the default for knowledge) tells HydraDB to auto-extract entities and relationships, which feeds the context graph in Notebook 04.

**Anticipated student question:** What happens if I change `type_` to `"memory"` here?  
**Answer:** Memory ingestion requires a `collection` (for example, a user or team id). Without one, the ingest call would fail. Knowledge lives at the database level and does not use collections.

### Query knowledge

```python
result = client.query(
    database="udemy_demo_db",
    query="Which team owns the Billing Sync Service?",
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
)
print(result.data.chunks[0].chunk_content)
```

```python
print_section('Query result snapshot')
print_query_result_summary(result, title='Billing Sync Service query summary')
print_info('The top chunk is shown above; the full response object is rendered below as JSON.')
print_json(result, title='Raw query response shape')
```

**Talking points:**
- A single `client.query()` runs metadata filtering, vector search, BM25 keyword search, graph traversal, and ranking.
- `query_by="hybrid"` combines semantic vector search with keyword matching; `"text"` would run keyword search only.
- `mode="thinking"` asks HydraDB to spend more retrieval effort; `"fast"` is useful when latency matters.
- The result object contains `data.chunks`, `data.graph_context`, and `data.additional_context`. Here we only inspect the top chunk to keep the demo simple.
- `print_query_result_summary` and `print_json` make the response shape visible; this helps students see that HydraDB returns far more than plain text chunks.

### Generate a grounded answer

```python
from src.hydradb_helpers import build_context_string

question = "Which team owns the Billing Sync Service and what does it do?"
result = client.query(
    database="udemy_demo_db",
    query=question,
    type="knowledge",
    query_by="hybrid",
    mode="thinking",
)
context = build_context_string(result)

completion = openai_client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "Answer only from the provided context."},
        {"role": "user", "content": f"""Context:
{context}

Question: {question}"""},
    ],
)
print(completion.choices[0].message.content)
```

```python
print_section('Grounded answer')
print_success(Text(completion.choices[0].message.content))
console.print(Panel(Text(context), title='Built context string (fed to the LLM)', border_style='green'))
```

**Talking points:**
- `build_context_string` turns the HydraDB response into a single formatted string containing chunks, entity paths, and any extra related context.
- The system prompt "Answer only from the provided context" is a guardrail against hallucination. It is simple but effective for demos.
- This is the complete RAG loop: ingest once, query as needed, format results, generate answer.
- Point out that `build_context_string` is the course helper; the SDK also exposes `hydra_db.helpers.build_string` for the same purpose.
- Printing the built context string in a panel lets students verify exactly what the LLM sees.

---

## Interactive moments

### Pause point 1
**Question:** Before running the first `client.query()` cell, ask students to predict what the top chunk will contain. Will it name a team, a service, or both? Run the cell and check.

### Pause point 2 — Predict before you run
**Question:** Before running the three worked-example questions, ask students to predict which question will need the most chunks and which will lean most on keyword matching. Run the loop and compare the retrieval summaries.

### Worked examples: three questions through the pipeline

The notebook runs three questions end-to-end. Each one queries HydraDB, builds a context string, and asks `gpt-4o-mini` to answer only from the retrieved context.

```python
questions = [
    "Which team owns the Billing Sync Service and what does it do?",
    "What security compliance standards does Acme Cloud support?",
    "How do services in Acme Cloud communicate with each other?",
]

for q in questions:
    print_section(f"Question: {q}")
    r = client.query(
        database="udemy_demo_db",
        query=q,
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
    )
    ctx = build_context_string(r)
    print_query_result_summary(r, title="Retrieval summary")
    completion = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Answer only from the provided context."},
            {"role": "user", "content": f"Context:\n{ctx}\n\nQuestion: {q}"},
        ],
    )
    print_success(Text(completion.choices[0].message.content))
    print()
```

**Teaching tip:** Use these examples to show that the same ingestion step supports many questions. Encourage students to substitute their own questions and compare retrieval summaries.

### Side-by-side: traditional RAG vs HydraDB

The notebook prints two columns:

```python
traditional = """
1. Load files (PDF, Markdown, TXT)
2. Split into overlapping chunks
3. Embed every chunk with an embedding model
4. Store vectors in a vector DB (FAISS/Pinecone/etc.)
5. Reconstruct context and feed the LLM
"""

hydradb = """
1. Call ingest_directory() — parsing, chunking, embedding, and indexing happen server-side
2. Call client.query() and build_context_string()
3. Feed the context to the LLM
"""

print_side_by_side(
    traditional,
    hydradb,
    left_title="Traditional 5-step RAG",
    right_title="HydraDB 1-step ingest + query",
)
```

**Discussion question:** Which steps in the traditional list are hardest to keep consistent when you change embedding models or chunk sizes? How does HydraDB remove that coordination burden?

### Experiment: tuning `max_results`

```python
experiment_question = 'What are the core services of Acme Cloud?'
print_section(f'Experiment question: {experiment_question}')

for max_results in [2, 5]:
    r = client.query(
        database='udemy_demo_db',
        query=experiment_question,
        type='knowledge',
        query_by='hybrid',
        mode='thinking',
        max_results=max_results,
    )
    print_query_result_summary(r, title=f'max_results={max_results}')
```

**Live-coding prompt 1:** Change `max_results` to `[1, 3, 10]` and rerun the cell. Ask students: At what point does adding more chunks stop improving the answer? When does it start hurting latency or token cost?

### Live-coding prompt 2
**Idea:** Change the query question to `"What integrations does the Billing Sync Service support?"` and rerun both the query and the grounded-answer cells. Show that the same pipeline answers different questions without changing ingestion.

### Discussion question 1
**Question:** When would you choose `query_by="text"` instead of `"hybrid"`? What are the trade-offs?

### Discussion question 2
**Question:** The system prompt says "Answer only from the provided context." What could go wrong if the context is incomplete or the question is outside the ingested docs? How would you handle that in production?

---

## Common pitfalls & misconceptions

1. **Querying before indexing is complete** — If a student runs the query cell immediately after ingestion, they may get empty results or outdated chunks. Catch this by checking the `ingest_directory` print output for `Ingested IDs` and confirming the helper returned without a `TimeoutError`. If results are empty, rerun the status polling cell or wait a few seconds.

2. **Confusing knowledge with memory** — Students sometimes try to pass `collection` to knowledge ingestion or omit it from memory ingestion. Remind them: knowledge is database-wide and uses `type="knowledge"`; memories are scoped to a collection and use `type="memory"`. This notebook only uses knowledge, so no `collection` appears.

3. **Expecting the LLM to know the answer without context** — Because the final answer comes from OpenAI, students may think the model already knows about the Billing Sync Service. Show them the system prompt constraint and demonstrate that changing the question to something not in the docs yields "I don't know" or a fabricated answer if the guardrail is removed.

4. **Ignoring the raw response shape** — Students may only look at the top chunk and miss `graph_context` and `additional_context`. Encourage them to inspect `print_json(result)` to see everything HydraDB returns; this prepares them for Notebook 04 (context graphs).

5. **Forgetting that `max_results` is a trade-off** — A low value can drop the chunk that answers the question; a high value wastes tokens and latency. There is no universal best setting; it depends on the expected question complexity and the chunk size.

6. **Assuming `infer=True` has no effect on knowledge** — By default, knowledge ingestion infers entities and relationships. If a student turns inference off, the context graph in Notebook 04 will be empty for those documents. Make sure they understand that ingestion choices affect downstream graph traversal.

---

## Wrap-up & next steps

- **What we built:** We created the `udemy_demo_db` database, ingested product documentation from `data/knowledge/product_docs` as knowledge, polled until indexing completed, queried with hybrid retrieval in thinking mode, formatted the returned chunks into LLM-ready text, and generated grounded answers with OpenAI.
- **What we added:** Rich-formatted output with `src.notebook_utils`, a Mermaid pipeline overview, three worked example questions, a side-by-side comparison of traditional RAG vs HydraDB, and a `max_results` experiment that trades context depth for latency and token cost.
- **Key takeaway:** HydraDB compresses the traditional RAG pipeline into two API concepts—ingest and query—while still exposing hybrid search, graph context, and ranking under the hood.
- **HydraDB docs reference:** [API Results](https://docs.hydradb.com/essentials/v2/api-results)
- **Next notebook:** [04_context_graphs.md](./04_context_graphs.md) — we will look at how HydraDB auto-extracts relationships from the same product docs and surfaces them as graph context.
