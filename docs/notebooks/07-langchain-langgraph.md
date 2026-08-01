# 07 — Integrating with LangChain & LangGraph

Replaces the typical stitched stack — vector DB + graph DB + memory store — with one `HydraDBRetriever`. Then wraps that retriever in a LangGraph agent.

```mermaid
flowchart LR
    A[User question] --> B[HydraDBRetriever]
    B --> C[format_docs]
    C --> D[Prompt]
    D --> E[LLM]
    E --> F[Answer]
```

## HydraDBRetriever

`src/hydradb_retriever.py` wraps `client.query(...)` in a LangChain `BaseRetriever`. The key fields are:

| Field | Default | Purpose |
|---|---|---|
| `client` | — | `HydraDB` instance |
| `database` | — | Database to search |
| `collection` | `None` | Required for memory queries |
| `query_type` | `"knowledge"` | `"knowledge"`, `"memory"`, or `"all"` |
| `query_by` | `"hybrid"` | `"hybrid"` or `"text"` |
| `mode` | `"thinking"` | `"thinking"` or `"fast"` |
| `graph_context` | `True` | Include graph relationships |
| `max_results` | `10` | Chunk limit |

```python
from src.hydradb_retriever import HydraDBRetriever

retriever = HydraDBRetriever(
    client=client,
    database="udemy_demo_db",
    query_type="knowledge",
    max_results=5,
)
```

## Drop it into an LCEL chain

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

print(chain.invoke("What team owns the Billing Sync Service?"))
```

## Use HydraDB as the context layer in LangGraph

```mermaid
stateDiagram-v2
    [*] --> retrieve_knowledge
    retrieve_knowledge --> retrieve_memory
    retrieve_memory --> generate
    generate --> [*]
```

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

output = graph.invoke({"question": "What should Dana know about Project Acme?"})
print(output["answer"])
```

## Before vs. after

**Before (stitched):**

```
FAISS/Pinecone (vector search)
      +
Neo4j (graph relationships)
      +
Custom memory dict/table (per-user preferences)
      +
Manual glue code to merge results from all three
```

**After (unified):**

```
HydraDBRetriever
  -> client.query(type="all", graph_context=True)
  -> vector + keyword + graph + memory, one call
```

## Key takeaway

HydraDB replaces the separate vector/graph/memory stack with one retriever. The LCEL and LangGraph code stays the same shape — only the data source changes.
