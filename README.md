# HydraDB Udemy Module — Beyond Traditional RAG

Companion code for the Udemy module **"Beyond Traditional RAG: Building Context-Aware AI with HydraDB"**.

## Quick start

1. Copy `.env.example` to `.env` and fill in your API keys.
2. Install dependencies with UV:
   ```bash
   uv sync
   ```
3. Activate the environment and start Jupyter:
   ```bash
   uv run jupyter lab
   ```

   Prefer plain `pip`? Use the pinned export instead: `pip install -r requirements.txt`.

## Documentation

Serve the visual companion docs locally:

```bash
uv run mkdocs serve
```

Build the static site:

```bash
uv run mkdocs build --strict
```

## Repository layout

- `notebooks/` — one notebook per video (00 is the Neo4j bridge).
- `src/` — shared helpers, LangChain retriever, and capstone support agent.
- `data/` — sample product docs, engineering notes, memories, and capstone data.
- `tests/` — smoke tests for the helper module.

## Video map

| Notebook | Video | Type | Existing course connection |
|---|---|---|---|
| `00_bridge_neo4j_to_hydradb.ipynb` | Better Alternatives to Neo4j | Bridge | Inserted after Section 26 |
| `01_introduction_to_hydradb.ipynb` | Introduction to HydraDB | Theory + Setup | Sections 1-3 |
| `02_core_concepts_five_primitives.ipynb` | Core Concepts — The 5 Primitives | Theory | Sections 6-7, 26 |
| `03_first_rag_pipeline.ipynb` | Building Your First RAG Pipeline | Hands-on | Sections 5, 7, 9 |
| `04_context_graphs.ipynb` | Context Graphs | Hands-on | Section 26 |
| `05_personalized_rag_memories.ipynb` | Personalized RAG with Memories | Hands-on | Section 20 |
| `06_multi_collection_metadata_filtering.ipynb` | Multi-Collection RAG & Metadata Filtering | Hands-on | NEW |
| `07_langchain_langgraph_integration.ipynb` | Integrating with LangChain & LangGraph | Hands-on | Sections 13-17 |
| `08_capstone_customer_support_agent.ipynb` | Capstone: Customer Support Agent | Project | Entire course |

## Notes

- HydraDB v2 SDK import: `from hydra_db import HydraDB`.
- Notebooks assume the kernel working directory is `hydradb-udemy-module/`.
