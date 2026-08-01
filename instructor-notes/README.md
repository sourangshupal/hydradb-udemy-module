# Instructor Notes

Lecture-ready guides for teaching the **Beyond Traditional RAG: Building Context-Aware AI with HydraDB** module.

Each file maps to one notebook and is designed for a 15–40 minute live session with pause points, live-coding prompts, discussion questions, Mermaid diagrams, and rich-formatted output tables/panels.

## Quick reference

| # | Instructor note | Notebook | Type | Teaching time |
|---|---|---|---|---|
| 00 | [Bridge: Better Alternatives to Neo4j](./00_bridge_neo4j_to_hydradb.md) | `notebooks/00_bridge_neo4j_to_hydradb.ipynb` | Theory + preview | 15–20 min |
| 01 | [Introduction to HydraDB](./01_introduction_to_hydradb.md) | `notebooks/01_introduction_to_hydradb.ipynb` | Theory + setup | 25–30 min |
| 02 | [Core Concepts: The 5 Primitives](./02_core_concepts_five_primitives.md) | `notebooks/02_core_concepts_five_primitives.ipynb` | Theory | 20–25 min |
| 03 | [First RAG Pipeline](./03_first_rag_pipeline.md) | `notebooks/03_first_rag_pipeline.ipynb` | Hands-on | 30–35 min |
| 04 | [Context Graphs](./04_context_graphs.md) | `notebooks/04_context_graphs.ipynb` | Hands-on | 25–30 min |
| 05 | [Personalized RAG with Memories](./05_personalized_rag_memories.md) | `notebooks/05_personalized_rag_memories.ipynb` | Hands-on | 25–30 min |
| 06 | [Multi-Collection & Metadata Filtering](./06_multi_collection_metadata_filtering.md) | `notebooks/06_multi_collection_metadata_filtering.ipynb` | Hands-on | 20–25 min |
| 07 | [LangChain & LangGraph Integration](./07_langchain_langgraph_integration.md) | `notebooks/07_langchain_langgraph_integration.ipynb` | Hands-on | 30–35 min |
| 08 | [Capstone: Customer Support Agent](./08_capstone_customer_support_agent.md) | `notebooks/08_capstone_customer_support_agent.ipynb` | Capstone | 35–40 min |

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

## How to use these notes

1. **Before class**: open the matching notebook in Jupyter and run it once to make sure the demo database is created and the outputs are fresh.
2. **During class**: follow the instructor note from top to bottom. The pause points and live-coding prompts are intentionally spaced so students stay engaged.
3. **After class**: point students to the notebook and the companion docs in `docs/` for self-study.

## Companion resources

- Student docs: `docs/` (serve locally with `uv run mkdocs serve`)
- Shared helpers: `src/hydradb_helpers.py`, `src/hydradb_retriever.py`, `src/notebook_utils.py`
- Sample data: `data/`
- HydraDB docs: https://docs.hydradb.com
