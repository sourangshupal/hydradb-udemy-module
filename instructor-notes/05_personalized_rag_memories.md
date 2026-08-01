# Instructor Notes: Personalized RAG with HydraDB Memories

## Overview

- **Notebook:** `05_personalized_rag_memories.ipynb`
- **Video topic:** Use per-user memories so the same query returns different, personally relevant answers.
- **Teaching time:** 25–30 minutes
- **Type:** Hands-on
- **Prerequisites:** Students should already know how to initialize `HydraDB`, run `client.query`, ingest knowledge, and distinguish databases from collections (notebooks 00–04).
- **Course connection:** This is Section 20, "Persistent Memory." It builds on the generic RAG pipeline from notebook 03 and the context-graph concepts in notebook 04, then leads directly into notebook 06 on multi-collection metadata filtering.

### Learning objectives

By the end of this session students should be able to:

1. Decide whether a piece of context should be stored as `knowledge` or as `memory`.
2. Ingest both explicit preferences (`infer=false`) and raw behavioral logs (`infer=true`) into a per-user collection.
3. Query memories with `type="memory"` and merge memories with shared knowledge using `type="all"`.
4. Explain why the `collection` parameter is the isolation boundary for personalization.
5. Compare the same raw log stored with `infer=true` versus `infer=false` and interpret the retrieved chunks and graph relations.
6. Describe how new memories compound with older ones and shift the top-ranked context over time.

### Documentation

- [HydraDB Memories](https://docs.hydradb.com/essentials/v2/memories)

---

## Conceptual narrative

### The “why”

A generic RAG system is like a public library: everyone gets the same books for the same question. But real assistants need to behave more like a personal aide who remembers that you hate raw API dumps, always want the business angle, or prefer deep technical dependency chains. Without memory, every conversation starts from zero.

HydraDB solves this by keeping two separate context layers. `Knowledge` is the shared reference material—product docs, changelogs, pricing sheets. `Memories` are per-collection signals about a specific user: explicit preferences they state outright and behavioral patterns HydraDB can derive from raw conversation logs. When a query arrives, HydraDB can search only memories, only knowledge, or both merged together with `type="all"`. The result is that Dana the Account Exec and Sam the Engineer can ask the exact same question about Project Acme and receive answers shaped by what the system knows about each of them.

This lesson also introduces a subtle but important design choice: the `infer` flag. When you already know the preference, set `infer=false` and HydraDB stores it verbatim. When you only have messy conversation transcripts, set `infer=true` and let HydraDB extract the structured preference. Both land in the same memory store for the same collection, so queries later surface the right signal.

Finally, the notebook demonstrates that memory is not static. When a new preference is added to an existing collection, it compounds with the existing memories and can change which chunks rank highest. The same query therefore evolves with the user.

### Key definitions

- **Memory:** Per-collection context such as preferences, conversation history, and inferred traits. Scoped to a `collection`, not the whole database.
- **`infer` flag:** Controls whether HydraDB derives structured preferences from raw text. `infer=false` stores the input verbatim; `infer=true` asks HydraDB to extract the insight.
- **`type="memory"`:** Query mode that retrieves only memory chunks for the specified collection.
- **`type="all"`:** Query mode that merges knowledge and memory results into a single ranked response.
- **Collection:** The isolation boundary inside a database. For B2C personalization, one collection typically equals one user.

---

## Mermaid workflow diagrams

### Memory-driven personalization pipeline

```mermaid
flowchart LR
    A[Raw user logs] --> B{infer=True?}
    B -->|Yes| C[Extract structured preferences]
    B -->|No| D[Store verbatim memory]
    C --> E[User memory collection]
    D --> E
    E --> F[Personalized query]
    F --> G[Answer tailored to user]
```

### Decision tree: knowledge vs memory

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

### Memory personalization data flow

```mermaid
flowchart LR
    A[Explicit preference] -->|infer=false| B[Stored verbatim]
    C[Raw conversation log] -->|infer=true| D[Derived preference]
    B --> E[Memory store<br/>collection=ae_dana]
    D --> E
    B --> F[Memory store<br/>collection=eng_sam]
    D --> F
    E --> G[Query type=memory<br/>collection=ae_dana]
    F --> H[Query type=memory<br/>collection=eng_sam]
    G --> I[Business-focused answer]
    H --> J[Technical answer]
```

### Step-by-step notebook flow

```mermaid
flowchart LR
    A[Cell 1: Load clients] --> B[Cell 2: Load sample conversations]
    B --> C[Cell 3: Ingest explicit + inferred memories]
    C --> D[Worked example 1: infer=True vs infer=False]
    D --> E[Cell 4: Query type=memory per collection]
    E --> F[Cell 5: Query type=all per collection]
    F --> G[Worked example 2: compounding memories]
    G --> H[Compare personalized outputs]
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


def _as_dict(obj):
    """Convert Pydantic/dict objects to plain dicts for notebook display."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "__dict__"):
        return vars(obj)
    return obj


print_title("Personalized RAG with HydraDB Memories", "Per-user memory recall that changes answers")
print_success("Clients ready")
```

**Talking points:**
- Same boilerplate as previous notebooks, now augmented with `src.notebook_utils` for rich titles, sections, tables, side-by-side comparisons, and Mermaid diagrams.
- Remind students that `OPENAI_API_KEY` is only needed if they later generate answers with GPT; HydraDB itself does not require OpenAI.
- The `_as_dict` helper normalizes SDK responses so the notebook can display them consistently regardless of whether the SDK returns a Pydantic model or a plain dict.

**Anticipated student question:** Do we need a new database for memories?  
**Answer:** No. The notebook reuses `udemy_demo_db`. Memories live inside collections (`ae_dana`, `eng_sam`) within that database.

### Load the personalization dataset

```python
import json

conversations = json.loads(
    (project_root / "data" / "memories" / "sample_conversations.json").read_text()
)

print_info(f"Loaded memory profiles for {len(conversations)} users: {', '.join(conversations)}")
```

**Talking points:**
- The JSON groups two users: `ae_dana` and `eng_sam`. Each has an explicit preference and a list of raw logs.
- These names become both the collection names and the user identifiers in this notebook.

### Ingest explicit and inferred memories

```python
from src.hydradb_helpers import ingest_and_wait

for collection, data in conversations.items():
    # Explicit preference (infer=false)
    explicit = data["explicit_preference"]
    ingest_and_wait(
        client,
        database="udemy_demo_db",
        type_="memory",
        payload={"memories": json.dumps([explicit])},
        collection=collection,
    )

    # Raw behavioral logs (infer=true)
    logs = data["raw_logs"]
    ingest_and_wait(
        client,
        database="udemy_demo_db",
        type_="memory",
        payload={"memories": json.dumps(logs)},
        collection=collection,
    )

print_success("Memories ingested")
```

**Talking points:**
- The loop iterates over users and ingests twice per user: once for the explicit preference, once for the raw logs.
- `infer=false` is the "just save what I said" mode; `infer=true` is the "read between the lines" mode.
- `ingest_and_wait` handles the `context.ingest` call and polls `context.status` until indexing completes or fails. It is not part of the HydraDB SDK; it lives in `src/hydradb_helpers.py`.

**Anticipated student question:** Why `json.dumps` the list instead of passing it directly?  
**Answer:** The HydraDB memory ingest endpoint expects the `memories` field as a JSON string. `json.dumps` matches the SDK contract.

### Worked example 1: `infer=True` vs `infer=False`

```python
print_section("Demonstration: infer=True vs infer=False")

raw_log_text = (
    "Dana said: 'I need pricing and ROI information for Project Acme, "
    "not technical implementation details.'"
)

infer_results = {}
for collection, infer_flag in [("infer_demo_false", False), ("infer_demo_true", True)]:
    ingest_and_wait(
        client,
        database="udemy_demo_db",
        type_="memory",
        payload={"memories": json.dumps([{"text": raw_log_text, "infer": infer_flag, "user_name": "dana"}])},
        collection=collection,
    )
    result = client.query(
        database="udemy_demo_db",
        collection=collection,
        query="Tell me about Project Acme.",
        type="memory",
        query_by="hybrid",
        mode="thinking",
    )
    infer_results[infer_flag] = result
    print_query_result_summary(result, title=f"Query Summary (infer={infer_flag})")

# Compare the top retrieved memory for each flag in a table.
rows = []
for infer_flag, result in infer_results.items():
    data = _as_dict(result.data if hasattr(result, "data") else result.get("data", {}))
    chunks = data.get("chunks", [])
    top_chunk = _as_dict(chunks[0]).get("chunk_content", "") if chunks else "No chunks"
    preview = top_chunk[:90] + "..." if len(top_chunk) > 90 else top_chunk

    graph_context = data.get("graph_context", {})
    query_paths = graph_context.get("query_paths", []) if isinstance(graph_context, dict) else []
    relations = []
    for path in query_paths:
        for triplet in path.get("triplets", []):
            src = (triplet.get("source") or {}).get("name", "")
            tgt = (triplet.get("target") or {}).get("name", "")
            pred = (triplet.get("relation") or {}).get("canonical_predicate", "")
            relations.append(f"[{src}] -> {pred} -> [{tgt}]")

    rows.append([str(infer_flag), str(len(chunks)), preview, "\n".join(relations[:3])])

print_table(
    "Infer Flag Comparison",
    ["Infer", "Chunks", "Top Memory Preview", "Graph Relations"],
    rows,
)

print_info("With infer=True, HydraDB extracts entities and relationships. With infer=False, the raw text is stored and retrieved verbatim.")
```

**Talking points:**
- This is the first new worked example. It isolates the `infer` flag by ingesting the exact same raw text twice, once verbatim and once with inference.
- The comparison table surfaces two differences: the content of the top chunk and the presence (or absence) of graph relations.
- Emphasize that `infer=true` changes what gets stored, not how hard the system searches at query time.

### Query memories per collection

```python
from src.hydradb_helpers import build_context_string

print_section("Querying memories per user")

question = "Tell me about Project Acme."
memory_results = {}

for collection in ["ae_dana", "eng_sam"]:
    result = client.query(
        database="udemy_demo_db",
        collection=collection,
        query=question,
        type="memory",
        query_by="hybrid",
        mode="thinking",
    )
    memory_results[collection] = result

    print_section(f"{collection} — type=memory")
    print_query_result_summary(result, title=f"Result summary for {collection}")

    # Build a compact table of the top memories.
    data = _as_dict(result.data if hasattr(result, "data") else result.get("data", {}))
    chunks = data.get("chunks", [])
    rows = []
    for i, chunk in enumerate(chunks[:3], start=1):
        content = _as_dict(chunk).get("chunk_content", "")
        rows.append([str(i), content[:100] + "..." if len(content) > 100 else content])
    print_table(f"Top memories for {collection}", ["Rank", "Memory preview"], rows)

    # Keep the full context string available for inspection.
    print_info("Full context string (LLM-ready):")
    print(build_context_string(result))
```

**Talking points:**
- The query string is identical for both users. The only variable is `collection`.
- `type="memory"` restricts the search to that user's memory store, so Dana sees business-focused snippets and Sam sees technical snippets.
- `build_context_string` is the course helper that mirrors the SDK's `hydra_db.helpers.build_string` formatting.
- Rich output now includes a query summary, a ranked table, and the LLM-ready context string.

### Query type=all: knowledge + memories merged

```python
print_section("Querying knowledge + memories together")

all_results = {}
for collection in ["ae_dana", "eng_sam"]:
    result = client.query(
        database="udemy_demo_db",
        collection=collection,
        query=question,
        type="all",
        query_by="hybrid",
        mode="thinking",
    )
    all_results[collection] = result

    print_section(f"{collection} — type=all")
    print_query_result_summary(result, title=f"Result summary for {collection}")

    # Show a side-by-side comparison of memory-only vs merged results.
    mem_data = _as_dict(memory_results[collection].data if hasattr(memory_results[collection], "data") else memory_results[collection].get("data", {}))
    all_data = _as_dict(result.data if hasattr(result, "data") else result.get("data", {}))
    mem_chunks = mem_data.get("chunks", [])
    all_chunks = all_data.get("chunks", [])
    mem_preview = "\n\n".join(_as_dict(c).get("chunk_content", "")[:120] + "..." for c in mem_chunks[:2])
    all_preview = "\n\n".join(_as_dict(c).get("chunk_content", "")[:120] + "..." for c in all_chunks[:2])
    print_side_by_side(
        mem_preview,
        all_preview,
        left_title=f"{collection}: memory only",
        right_title=f"{collection}: knowledge + memory",
    )

    print_info("Full merged context string (LLM-ready):")
    print(build_context_string(result))
```

**Talking points:**
- `type="all"` merges the database-wide knowledge with the user's collection-scoped memories.
- The result is a single ranked list, not two separate lists. HydraDB decides which chunks are most relevant.
- This is the production pattern: shared facts plus personal flavor in one query.
- The side-by-side view makes it easy to see how knowledge changes the retrieved mix for each user.

**Anticipated student question:** What happens if a memory contradicts the knowledge?  
**Answer:** Both appear in the retrieved context; the downstream LLM sees them and must reconcile them. HydraDB surfaces relevant context; it does not arbitrate truth.

### Worked example 2: compounding memories

```python
print_section("Adding a synthetic memory to ae_dana")

new_memory = {
    "text": "Dana also said: 'When discussing Project Acme, include a competitive comparison against our top rival.'",
    "infer": True,
    "user_name": "dana",
}

ingest_and_wait(
    client,
    database="udemy_demo_db",
    type_="memory",
    payload={"memories": json.dumps([new_memory])},
    collection="ae_dana",
)

print_success("Synthetic memory ingested")

result_after = client.query(
    database="udemy_demo_db",
    collection="ae_dana",
    query=question,
    type="memory",
    query_by="hybrid",
    mode="thinking",
)

print_query_result_summary(result_after, title="Query summary after synthetic memory")

# Show how the top result changed.
before_data = _as_dict(memory_results["ae_dana"].data if hasattr(memory_results["ae_dana"], "data") else memory_results["ae_dana"].get("data", {}))
after_data = _as_dict(result_after.data if hasattr(result_after, "data") else result_after.get("data", {}))
before_chunks = before_data.get("chunks", [])
after_chunks = after_data.get("chunks", [])
before_text = _as_dict(before_chunks[0]).get("chunk_content", "") if before_chunks else "N/A"
after_text = _as_dict(after_chunks[0]).get("chunk_content", "") if after_chunks else "N/A"

print_side_by_side(
    before_text[:180] + "..." if len(before_text) > 180 else before_text,
    after_text[:180] + "..." if len(after_text) > 180 else after_text,
    left_title="Before synthetic memory",
    right_title="After synthetic memory",
)

print_warning("Notice how the new preference compounds with existing memories, shifting the top-ranked result.")
```

**Talking points:**
- This example shows that memory is dynamic. Adding one new instruction can reorder the retrieved context.
- Use the side-by-side panel to call out the changed top-ranked chunk.
- This is a good moment to discuss memory decay, updating stale preferences, and versioning user profiles in production.

---

## Interactive moments

### Pause point 1
**Question:** Before running the `infer=True` vs `infer=False` worked example, ask students to predict what will be different in the retrieved chunks and in the graph relations. Run the cell and compare.

### Pause point 2
**Question:** Before running the `type="memory"` queries, ask students to predict which collection will rank higher: the explicit preference or the raw behavioral log. Run the cell and compare.

### Pause point 3
**Question:** Before adding the synthetic memory to `ae_dana`, ask students to predict how the top-ranked memory will change. Will the new instruction dominate, blend in, or be ignored? Run the cell and check.

### Live-coding prompt 1
**Idea:** Add a third synthetic user (`pm_priya`) with an explicit preference for "project management timelines and Gantt charts." Ingest the memory and query it live to show the pattern generalizes.

### Live-coding prompt 2
**Idea:** Ingest a contradictory memory into `ae_dana` (e.g., "Actually, Dana now wants technical details for Project Acme") and re-query. Discuss how the ranking shifts and how a production system might handle preference conflicts.

### Discussion question 1
When would you choose `infer=true` over `infer=false` in a production assistant? What are the risks of each?

### Discussion question 2
Does `type="all"` always make sense, or are there applications where you would intentionally query only `memory` or only `knowledge`?

### Discussion question 3
How would you design a memory-management policy so that old preferences do not permanently override newer ones?

---

## Common pitfalls & misconceptions

1. **Forgetting that `collection` scopes both ingest and status polling** — If you ingest into `collection="ae_dana"` but later query without a collection or with the wrong one, results will be missing or appear to come from the wrong user. Always use the same collection string for ingest, status, and query.

2. **Thinking `infer=true` means "search harder"** — It does not change retrieval; it changes what is stored. `infer=true` tells HydraDB to derive structured preferences from raw text during ingestion. Clarify this before students run the cells.

3. **Assuming `type="all"` doubles the answer length** — It returns one merged, ranked result. The LLM prompt is still bounded by the context window; relevance ranking, not concatenation, determines what the model sees.

4. **Expecting `infer=true` and `infer=false` to return identical chunks** — The same raw text can produce very different stored representations. Verbatim storage retrieves the raw text; inferred storage retrieves extracted entities and relationships. Compare the two explicitly so students see the difference.

5. **Ignoring demo cleanup when re-running** — The `infer_demo_false` and `infer_demo_true` collections are created only for comparison. If students run the notebook multiple times, duplicate memories may accumulate and skew the comparison table. Mention that these collections are throwaway and can be deleted or renamed between runs.

6. **Treating memory as immutable** — New memories compound with old ones and can change top-ranked results. Students should think of memory as a living profile, not a static fact cache.

---

## Wrap-up & next steps

- **What we built:** We ingested two kinds of memories—explicit preferences and raw conversation logs—into per-user collections for Dana and Sam. We compared the same raw log stored with `infer=true` versus `infer=false`, showed that the same query returns different memory results depending on the collection, demonstrated that `type="all"` merges those memories with shared knowledge for a fully personalized answer, and added a synthetic memory to show how memories compound over time.
- **Key takeaway:** In HydraDB, personalization is a collection-scoped memory problem, not a prompt-engineering trick.
- **Next notebook:** [06_multi_collection_metadata_filtering.md](./06_multi_collection_metadata_filtering.md) — move from one collection per user to querying across multiple collections with metadata filters.
