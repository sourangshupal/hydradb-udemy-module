# Instructor Notes: 07 — Integrating HydraDB with LangChain & LangGraph

## Overview

- **Notebook:** `07_langchain_langgraph_integration.ipynb`
- **Video topic:** Drop HydraDB into a LangChain retriever and a LangGraph agent so students see one unified backend replace a stitched retrieval stack.
- **Teaching time:** 35–40 minutes
- **Type:** Hands-on
- **Prerequisites:**
  - Completed notebooks 01–06 (understands `client.query`, `context.ingest`, status polling, and collection isolation).
  - A working `.env` with `HYDRA_DB_API_KEY` and `OPENAI_API_KEY`.
  - Basic familiarity with LangChain `BaseRetriever`, LCEL, and `langgraph` `StateGraph`.
- **Course connection:** This notebook sits between multi-collection/metadata filtering (notebook 06) and the capstone customer-support agent (notebook 08). It answers the question: *"I already know how to query HydraDB directly — how do I plug it into the frameworks I actually use?"*

### Learning objectives

By the end of this session students should be able to:

1. Instantiate `HydraDBRetriever` and explain how it maps `client.query(...)` to LangChain `Document` objects.
2. Wire the retriever into an LCEL chain so the same question produces a grounded answer.
3. Build a minimal LangGraph agent that retrieves `knowledge` and `memory` in separate nodes, then generates an answer.
4. Choose the right `type` (`knowledge`/`memory`/`all`) and collection for a given retrieval task.
5. Compare `graph_context=True` and `graph_context=False` and decide when the extra relationship context is worth the token/latency cost.
6. Sketch a Corrective RAG loop that rewrites and re-retrieves when the initial context is not relevant enough.
7. Explain how a supervisor/hierarchical agent can reuse one `HydraDBRetriever` with different parameters for specialist agents.

---

## Conceptual narrative

### The “why”

Most production RAG systems today feel like a weekend plumbing project: a vector database for semantic search, a graph database for relationships, a key-value table or cache for per-user memory, and a pile of glue code to merge everything before it reaches the LLM. Each piece has its own client, its own query language, its own failure mode. LangChain and LangGraph give you the *shape* of the application, but they don’t fix the fragmentation underneath.

HydraDB flips that stack. The same `client.query()` call already runs metadata filtering, vector search, BM25 keyword search, graph traversal, and ranking. So instead of teaching students how to duct-tape three databases together, this lesson shows them how to expose that unified query as a first-class LangChain retriever and then use it as the memory/knowledge layer inside LangGraph state machines — including a Corrective RAG loop and a supervisor/hierarchical pattern.

A useful analogy: imagine a hotel concierge. The stitched stack is a guest asking one person for directions, a second person for restaurant recommendations, and a third person for their room preferences — then the guest has to synthesize the answers. HydraDB is a single concierge who already has the map, the menu, and the guest profile, and hands back one coherent answer. LangChain/LangGraph is just the script that tells the concierge when to speak and in what order.

### Key definitions

- **`HydraDBRetriever`:** A LangChain `BaseRetriever` defined in `src/hydradb_retriever.py`. It forwards a query to `client.query(...)` and converts HydraDB chunks into LangChain `Document` objects.
- **LCEL chain:** LangChain Expression Language pipeline. In this notebook it looks like `{"context": retriever | format_docs, "question": RunnablePassthrough()} | prompt | llm | parser`.
- **LangGraph `StateGraph`:** A state-machine orchestrator. Nodes are Python functions; edges define order. The notebook uses it for a three-node agent, a Corrective RAG loop, and a supervisor sketch.
- **`build_context_string`:** Helper from `src/hydradb_helpers.py` that turns a HydraDB query response into a single LLM-ready string, including chunks and graph triplets.
- **`type="all"`:** A single query that asks HydraDB to return merged, ranked results from both knowledge and memory sources.
- **`graph_context`:** Boolean flag that tells HydraDB to include `chunk_relations` and `query_paths` in the response, helping the LLM reason across connected entities.
- **Corrective RAG (CRAG):** An agentic pattern that grades retrieved context for relevance and rewrites/re-retrieves if the grade is poor.
- **`src.notebook_utils`:** Shared formatting helpers (`mermaid`, `print_title`, `print_section`, `print_info`, `print_success`, `print_warning`, `print_table`, `print_json`, `print_query_result_summary`, `print_side_by_side`) used to render rich output and diagrams in the notebook.

### Relevant documentation

Point students to the notebook’s doc links:

- **Query API / response shape:** https://docs.hydradb.com/essentials/v2/query

---

## Mermaid workflow diagrams

### Architecture: stitched systems vs. unified HydraDB

```mermaid
graph LR
    subgraph BEFORE["Before: stitched stack"]
        V[(FAISS / Pinecone)]
        G[(Neo4j / graph DB)]
        M[(Custom memory table)]
        GLUE["Manual merge code"]
        V --> GLUE
        G --> GLUE
        M --> GLUE
    end

    subgraph AFTER["After: HydraDB"]
        R["HydraDBRetriever"]
        H[(HydraDB)]
        R -->|client.query type=all graph_context=True| H
    end

    BEFORE -->|replaced by| AFTER
```

**Talking point:** This is the “before and after” slide. The left side is what most teams actually build; the right side is what this notebook enables.

### LangGraph state flow

```mermaid
stateDiagram-v2
    [*] --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> [*]
```

### Knowledge vs memory decision tree

```mermaid
flowchart TD
    A[What do you want to retrieve?] --> B{Is it user-specific?}
    B -->|No| C[Knowledge<br/>type=knowledge]
    B -->|Yes| D{Stored as raw signal or explicit fact?}
    D -->|Explicit fact| E[Memory infer=false]
    D -->|Raw conversation / log| F[Memory infer=true]
    E --> G[Memory<br/>type=memory, collection=user]
    F --> G
    C --> H[Could also use type=all for merged results]
    G --> H
```

### Corrective RAG loop

```mermaid
graph TD
    START --> RETRIEVE[HydraDB retrieve]
    RETRIEVE --> GRADE{Grade relevance}
    GRADE -->|relevant| GENERATE[Generate answer]
    GRADE -->|not relevant| REWRITE[Rewrite query]
    REWRITE --> RETRIEVE2[HydraDB retrieve again]
    RETRIEVE2 --> GENERATE
    GENERATE --> END
```

### Supervisor / hierarchical agents

```mermaid
graph TD
    SUP[Supervisor Agent] --> TECH[Tech Support Agent]
    SUP --> CS[Customer Success Agent]
    SUP --> ESC[Escalation Agent]
    TECH --> R1[HydraDBRetriever knowledge]
    CS --> R2[HydraDBRetriever memory]
    ESC --> R3[HydraDBRetriever graph_context=True]
    R1 --> H[(HydraDB)]
    R2 --> H
    R3 --> H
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
from rich.panel import Panel

client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

# Rich-formatting helpers used throughout this notebook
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

print_success("Clients and notebook utilities ready")
```

**Talking points:**
- Emphasize that `src/` is on `sys.path` so the notebook can import `src/hydradb_retriever.py`, `src/hydradb_helpers.py`, and `src/notebook_utils.py` without installing a package.
- The `src.notebook_utils` imports are new in the upgraded notebooks. They are purely presentational — they make outputs easier to read and diagrams easier to render, but they do not change HydraDB behavior.
- The OpenAI client is only needed for the final generation node; HydraDB itself does not require it.

**Anticipated student question:** *Why do we need two clients?*  
**Answer:** `HydraDB` is the retrieval/context backend. `OpenAI` is the generation backend. They are separate services with separate API keys.

### HydraDBRetriever

```python
from src.hydradb_retriever import HydraDBRetriever

retriever = HydraDBRetriever(
    client=client,
    database="udemy_demo_db",
    query_type="knowledge",
    max_results=5,
)

print_success("HydraDBRetriever ready")
print_info("Configuration: database=udemy_demo_db, query_type=knowledge, max_results=5")
```

**Talking points:**
- `HydraDBRetriever` is a thin wrapper around `client.query(...)`. It exists so the rest of the LangChain ecosystem can treat HydraDB like any other retriever.
- Notice the default values: `query_by="hybrid"`, `mode="thinking"`, `graph_context=True`. These mirror the direct SDK calls students used in earlier notebooks.
- The retriever returns `list[Document]` with `page_content` from `chunk_content` and metadata including `source_title`, `chunk_uuid`, `relevancy_score`, and `graph_relations`.

**Anticipated student question:** *Can I pass a collection here?*  
**Answer:** Yes — set `collection="ae_dana"` and `query_type="memory"` if you want the retriever scoped to a single user/collection.

### LCEL chain

```python
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

prompt = ChatPromptTemplate.from_template("""
Answer the question using only the context below.

Context:
{context}

Question:
{question}
""")

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def format_docs(docs):
    return "\n\n".join(d.page_content for d in docs)

chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

print_title("LCEL RAG pipeline", "Three questions, one retriever")

questions = [
    "What team owns the Billing Sync Service?",
    "Which services depend on the Auth Service?",
    "What compliance certifications does Acme Cloud hold?",
]

for question in questions:
    print_section(f"Question: {question}")
    docs = retriever.invoke(question)
    print_query_result_summary(client.query(
        database="udemy_demo_db",
        query=question,
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        max_results=5,
    ), title="Retrieved context")
    answer = chain.invoke(question)
    print(Panel(answer, title="Answer", border_style="green"))
```

**Talking points:**
- `retriever | format_docs` is the magic glue: the retriever receives the question, HydraDB runs the query, and `format_docs` joins the chunks.
- The prompt only references `{context}` and `{question}`, so the LLM is forced to ground its answer in retrieved text.
- This is the “drop-in replacement” moment: students previously might have used `FAISS` or `Pinecone` as the retriever; now they swap in `HydraDBRetriever` with no other chain changes.
- The upgraded notebook loops over three questions and uses `print_query_result_summary` and `Panel` so students can inspect retrieved context and the final answer side by side.

### LangGraph agent with knowledge + memory

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from src.hydradb_helpers import build_context_string

class AgentState(TypedDict):
    question: str
    knowledge_context: str
    memory_context: str
    answer: str

def retrieve_knowledge(state):
    result = client.query(
        database="udemy_demo_db",
        query=state["question"],
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        max_results=5,
    )
    return {"knowledge_context": build_context_string(result)}

def retrieve_memory(state):
    result = client.query(
        database="udemy_demo_db",
        collection="ae_dana",
        query=state["question"],
        type="memory",
        query_by="hybrid",
        max_results=3,
    )
    return {"memory_context": build_context_string(result)}

def generate(state):
    messages = [
        {"role": "system", "content": "Answer from the provided knowledge and user history."},
        {"role": "user", "content": f"Knowledge:\n{state['knowledge_context']}\n\nUser history:\n{state['memory_context']}\n\nQuestion: {state['question']}"},
    ]
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
    )
    return {"answer": response.choices[0].message.content}

builder = StateGraph(AgentState)
builder.add_node("retrieve_knowledge", retrieve_knowledge)
builder.add_node("retrieve_memory", retrieve_memory)
builder.add_node("generate", generate)
builder.add_edge(START, "retrieve_knowledge")
builder.add_edge("retrieve_knowledge", "retrieve_memory")
builder.add_edge("retrieve_memory", "generate")
builder.add_edge("generate", END)
graph = builder.compile()

question = "What should Dana know about Project Acme?"
print_title("3-node LangGraph agent", question)
output = graph.invoke({"question": question})

print_section("Final agent state")
print_json(output, title="LangGraph state")

print_section("Generated answer")
print(Panel(output["answer"], title="Answer", border_style="green"))

if os.environ.get("LANGCHAIN_TRACING_V2") == "true":
    project = os.environ.get("LANGCHAIN_PROJECT", "default")
    print_info(f"View trace: https://smith.langchain.com/o/-/projects/p/{project}")
```

**Talking points:**
- The state object is just a typed dictionary. Each node returns only the keys it updates, which LangGraph merges back into the state.
- Knowledge is database-wide (`type="knowledge"`, no collection); memory is scoped to `collection="ae_dana"` (`type="memory"`). This is the same pattern students saw in notebook 05.
- `build_context_string` is used instead of the retriever because LangGraph nodes work with raw strings, not `Document` objects.
- If `LANGCHAIN_TRACING_V2=true`, the notebook prints a LangSmith trace URL so students can inspect the graph run.

### Experiment: `graph_context=True` vs `graph_context=False`

This is a new worked example in the upgraded notebook. Run the same question both ways and compare.

```python
question = "What incident affected services that depend on the Auth Service?"

results = {}
for use_graph in (False, True):
    print_section(f"Retrieving with graph_context={use_graph}")
    result = client.query(
        database="udemy_demo_db",
        query=question,
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        graph_context=use_graph,
        max_results=5,
    )
    print_query_result_summary(result, title=f"Summary (graph_context={use_graph})")
    results[use_graph] = build_context_string(result)

print_section("Side-by-side context comparison")
print_side_by_side(
    results[False],
    results[True],
    left_title="graph_context=False",
    right_title="graph_context=True",
)

print_warning(
    "When graph_context=True, HydraDB includes chunk_relations and query_paths. "
    "This helps the LLM reason across connected entities at the cost of slightly more tokens/latency."
)
```

**Talking points:**
- This is a deliberate “knob-turning” exercise. Students should see that `graph_context=True` adds relationship information that can improve multi-hop answers.
- The `print_side_by_side` helper makes the difference concrete.
- Emphasize the trade-off: more tokens and latency in exchange for multi-hop reasoning power.

### Corrective RAG with HydraDB

This is another new worked example. The graph grades relevance, rewrites the query if needed, and re-retrieves.

```python
from typing import Literal

class CRAGState(TypedDict):
    question: str
    rewritten: str
    context: str
    grade: Literal["relevant", "not_relevant"]
    answer: str

def crag_retrieve(state):
    query = state.get("rewritten") or state["question"]
    result = client.query(
        database="udemy_demo_db",
        query=query,
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        graph_context=True,
        max_results=5,
    )
    return {"context": build_context_string(result)}

def crag_grade(state):
    grading_prompt = f"""
You are grading whether the context is useful to answer the question.
Reply with exactly one word: relevant or not_relevant.

Question: {state['question']}
Context: {state['context']}
"""
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": grading_prompt}],
        temperature=0,
    )
    grade = response.choices[0].message.content.strip().lower()
    if "not_relevant" in grade:
        return {"grade": "not_relevant"}
    return {"grade": "relevant"}

def crag_rewrite(state):
    rewrite_prompt = f"""
Rewrite the following question to be more specific and retrieval-friendly.
Return only the rewritten question.

Original question: {state['question']}
"""
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": rewrite_prompt}],
        temperature=0,
    )
    rewritten = response.choices[0].message.content.strip()
    return {"rewritten": rewritten}

def crag_generate(state):
    messages = [
        {"role": "system", "content": "Answer from the provided context."},
        {"role": "user", "content": f"Context:\n{state['context']}\n\nQuestion: {state['question']}"},
    ]
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
    )
    return {"answer": response.choices[0].message.content}

from langgraph.graph import END

crag_builder = StateGraph(CRAGState)
crag_builder.add_node("retrieve", crag_retrieve)
crag_builder.add_node("grade", crag_grade)
crag_builder.add_node("rewrite", crag_rewrite)
crag_builder.add_node("generate", crag_generate)

crag_builder.add_edge(START, "retrieve")
crag_builder.add_edge("retrieve", "grade")

def route_grade(state):
    return "rewrite" if state["grade"] == "not_relevant" else "generate"

crag_builder.add_conditional_edges("grade", route_grade)
crag_builder.add_edge("rewrite", "retrieve")
crag_builder.add_edge("generate", END)
crag_graph = crag_builder.compile()

print_title("Corrective RAG", "Question: latest Auth Service incident impact")
crag_question = "What was the impact of the latest Auth Service incident?"
crag_output = crag_graph.invoke({"question": crag_question})
print_section("Final CRAG state")
print_json(crag_output, title="CRAG state")
print(Panel(crag_output["answer"], title="CRAG answer", border_style="green"))
```

**Talking points:**
- Corrective RAG is the first loop in the course. It shows students that not every query needs to be answered on the first try.
- HydraDB’s hybrid search and optional graph context make the fallback retrieval stronger.
- The grade node is intentionally simple — one LLM call returning `relevant` or `not_relevant`. In production, students might replace this with a classifier, a threshold on relevancy scores, or a combination.

### Scaling out: Supervisor & Hierarchical agents

The notebook closes by showing how the same retriever can be reused across specialist agents.

```python
print_table(
    title="Specialist retriever configs",
    columns=["Agent", "query_type", "collection", "graph_context", "Use case"],
    rows=[
        ["Tech Support", "knowledge", "—", "False", "Product docs & runbooks"],
        ["Customer Success", "memory", "{user_collection}", "False", "Personal preferences & history"],
        ["Escalation", "all", "—", "True", "Trace dependencies & blast radius"],
    ],
)
```

**Talking points:**
- This bridges into notebook 08 (capstone customer-support agent). A supervisor can delegate to specialists, and each specialist is just a retriever with different parameters.
- The key insight: no new database is needed for each specialist. HydraDB’s unified query engine handles vector, keyword, graph, and memory search through one client.

---

## Interactive moments

### Pause point 1
**Question:** Before running the LCEL chain, ask students: *“What will happen if we change `query_type="knowledge"` to `query_type="memory"` on the retriever but leave `collection=None`?”*  
**Expected answer:** The retriever will query memory without a collection scope and likely return global memory results or none, depending on what was ingested. Memory is per-collection, so a real user-memory retrieval needs a collection.

### Live-coding prompt 1
**Idea:** Modify the retriever to target Dana’s memory and rerun the chain:  
```python
memory_retriever = HydraDBRetriever(
    client=client,
    database="udemy_demo_db",
    collection="ae_dana",
    query_type="memory",
    max_results=3,
)
```  
Then swap it into the chain and ask a personal-history question like *“What has Dana complained about before?”*

### Pause point 2 (new)
**Question:** Before the `graph_context=True` vs `False` experiment, ask: *“For the question ‘What incident affected services that depend on the Auth Service?’, which setting do you expect to give a better answer, and why?”*  
**Expected answer:** `graph_context=True` should do better because the answer requires traversing the dependency relationship from Auth Service to its dependents, which graph context supplies.

### Live-coding prompt 2 (new)
**Idea:** Add a fourth question to the LCEL loop, then ask students to predict which of the three `query_type` values (`knowledge`, `memory`, `all`) would be most appropriate for it. Run it both ways and compare.

### Pause point 3 (new)
**Question:** Before running the Corrective RAG graph, ask: *“What kind of question would force the `rewrite` branch to run? How would you know from the final state?”*  
**Expected answer:** A vague or ambiguous question (e.g., “Tell me about the issue”) would likely get graded `not_relevant`, trigger a rewrite, and the final state would show a non-empty `rewritten` field.

### Discussion question 1
**Question:** *Why might you still want separate `retrieve_knowledge` and `retrieve_memory` nodes in LangGraph instead of a single node that calls `type="all"`?*  
**Talking points:** Separate nodes let you tune result counts per primitive, apply different metadata filters, inspect/traces each stage independently, and fail gracefully if one source is empty.

### Discussion question 2
**Question:** *What is the practical difference between the LCEL chain and the LangGraph agent in this notebook? When would you choose one over the other?*  
**Talking points:** LCEL is great for simple retrieval → generation pipelines. LangGraph becomes worth it as soon as you need loops, conditional edges, human-in-the-loop, or explicit state across multiple retrieval sources.

### Discussion question 3 (new)
**Question:** *When is Corrective RAG overkill?*  
**Talking points:** CRAG adds latency and an extra LLM call. It is most valuable when queries are ambiguous, when retrieval quality is variable, or when the cost of a wrong answer is high. For well-formed questions over clean knowledge bases, a single retrieval pass may be enough.

---

## Common pitfalls & misconceptions

1. **Forgetting that memory needs a collection.** — If a student gets empty memory results, check that `collection="ae_dana"` was passed to the query or retriever. Memory is scoped per collection; without it, HydraDB does not know whose history to read.
2. **Thinking the retriever returns raw strings.** — `HydraDBRetriever` returns `list[Document]`. In LangGraph nodes that need a plain string prompt, use `build_context_string(result)` directly on the SDK response, not the retriever output.
3. **Expecting graph context automatically.** — `graph_context=True` is the default in the retriever, but if a student disables it or their data has no extracted relationships, `graph_relations` in metadata will be empty. Remind them graph context depends on previously ingested data and the query pipeline.
4. **Always leaving `graph_context=True` on.** — Graph context helps multi-hop reasoning but costs extra tokens and latency. For simple lookup questions, `graph_context=False` is faster and cheaper.
5. **Trusting the CRAG grader blindly.** — A single LLM call grading relevance can be brittle. Production implementations may want to combine the grade with HydraDB relevancy scores or a small classifier.
6. **Confusing `type` and `collection`.** — `type="memory"` selects the memory store; `collection="ae_dana"` selects whose memory. Passing one without the other is a common source of empty results.

---

## Wrap-up & next steps

- **What we built:** A `HydraDBRetriever` that plugs into a standard LCEL chain; a three-node LangGraph agent that retrieves product knowledge, retrieves per-user memory from `ae_dana`, and generates a personalized answer; a `graph_context` comparison experiment; a Corrective RAG loop that rewrites and re-retrieves; and a supervisor/hierarchical sketch showing how specialist agents reuse the same retriever with different parameters.
- **Key takeaway:** HydraDB can replace the stitched vector-store + graph-DB + memory-table stack with one retriever that already speaks the LangChain/LangGraph shape.
- **Next notebook:** [08_capstone_customer_support_agent.md](08_capstone_customer_support_agent.md) — we will combine everything into a production-style customer-support agent.
