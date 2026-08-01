# Instructor Notes

These are lecture-ready guides for instructors teaching the module live. Each guide maps to one notebook and includes learning objectives, conceptual narrative, Mermaid diagrams, curated code walkthroughs, pause points, live-coding prompts, and discussion questions.

The source files live in the repository's [`instructor-notes/`](https://github.com/sourangshupal/hydradb-udemy-module/tree/main/instructor-notes) folder so they can be edited alongside the notebooks.

## Quick reference

| # | Guide | Notebook | Type | Time |
|---|---|---|---|---|
| 00 | [Bridge: Better Alternatives to Neo4j](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/00_bridge_neo4j_to_hydradb.md) | `notebooks/00_bridge_neo4j_to_hydradb.ipynb` | Theory + preview | 15–20 min |
| 01 | [Introduction to HydraDB](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/01_introduction_to_hydradb.md) | `notebooks/01_introduction_to_hydradb.ipynb` | Theory + setup | 25–30 min |
| 02 | [Core Concepts: The 5 Primitives](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/02_core_concepts_five_primitives.md) | `notebooks/02_core_concepts_five_primitives.ipynb` | Theory | 20–25 min |
| 03 | [First RAG Pipeline](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/03_first_rag_pipeline.md) | `notebooks/03_first_rag_pipeline.ipynb` | Hands-on | 30–35 min |
| 04 | [Context Graphs](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/04_context_graphs.md) | `notebooks/04_context_graphs.ipynb` | Hands-on | 25–30 min |
| 05 | [Personalized RAG with Memories](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/05_personalized_rag_memories.md) | `notebooks/05_personalized_rag_memories.ipynb` | Hands-on | 25–30 min |
| 06 | [Multi-Collection & Metadata Filtering](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/06_multi_collection_metadata_filtering.md) | `notebooks/06_multi_collection_metadata_filtering.ipynb` | Hands-on | 20–25 min |
| 07 | [LangChain & LangGraph Integration](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/07_langchain_langgraph_integration.md) | `notebooks/07_langchain_langgraph_integration.ipynb` | Hands-on | 30–35 min |
| 08 | [Capstone: Customer Support Agent](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/instructor-notes/08_capstone_customer_support_agent.md) | `notebooks/08_capstone_customer_support_agent.ipynb` | Capstone | 35–40 min |

## Teaching arc

```mermaid
flowchart LR
    00[00 — Bridge from Neo4j] --> 01[01 — Intro & Setup]
    01 --> 02[02 — 5 Primitives]
    02 --> 03[03 — First RAG Pipeline]
    03 --> 04[04 — Context Graphs]
    04 --> 05[05 — Personalized Memories]
    05 --> 06[06 — Multi-Collection Security]
    06 --> 07[07 — LangChain & LangGraph]
    07 --> 08[08 — Capstone Agent]
```

## How to use the guides

1. **Before class**, run the matching notebook once so demo databases are created and outputs are fresh.
2. **During class**, follow the guide top-to-bottom. Pause points and live-coding prompts are spaced to keep students engaged.
3. **After class**, point students back to the notebook and the companion docs on this site for self-study.
