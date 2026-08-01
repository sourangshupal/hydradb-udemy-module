<div align="center">

# 🚀 HydraDB Udemy Module

**Beyond Traditional RAG: Building Context-Aware AI with HydraDB**

Companion code, notebooks, and documentation for the Udemy module that teaches you how to move beyond plain vector retrieval and build RAG pipelines with **graph context**, **personalized memories**, **multi-collection security**, and **LangGraph agents**.

[![Python](https://img.shields.io/badge/python-3.12-blue.svg?logo=python&logoColor=white)](https://www.python.org/downloads/release/python-3120/)
[![UV](https://img.shields.io/badge/uv-package%20manager-8A2BE2.svg)](https://docs.astral.sh/uv/)
[![HydraDB SDK](https://img.shields.io/badge/HydraDB%20SDK-v2-0A66C2.svg)](https://hydradb.com)
[![Tests](https://img.shields.io/badge/tests-pytest-green.svg?logo=pytest&logoColor=white)](tests/)
[![MkDocs](https://img.shields.io/badge/docs-MkDocs%20Material-526CFE.svg?logo=materialdesign&logoColor=white)](https://squidfunk.github.io/mkdocs-material/)
[![License](https://img.shields.io/badge/license-MIT-lightgrey.svg)](LICENSE)

</div>

---

## 📖 Table of Contents

- [🎯 What is this project?](#-what-is-this-project)
- [✨ What you'll build](#-what-youll-build)
- [🛠 Tech Stack](#-tech-stack)
- [📁 Repository Structure](#-repository-structure)
- [🚀 Quick Start](#-quick-start)
- [🔐 Environment Variables](#-environment-variables)
- [📓 Notebook Guide](#-notebook-guide)
- [🧹 Cleanup Report](#-cleanup-report)
- [🧪 Testing](#-testing)
- [📚 Documentation](#-documentation)
- [🏗️ Architecture](#%EF%B8%8F-architecture)
- [🔧 Troubleshooting](#-troubleshooting)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [🙏 Acknowledgements](#-acknowledgements)

---

## 🎯 What is this project?

This repository is the **official companion codebase** for the Udemy module *"Beyond Traditional RAG: Building Context-Aware AI with HydraDB."*

It contains:

- 📓 **9 progressive Jupyter notebooks** (`00`–`08`) covering every video lesson.
- 🐍 **Reusable Python helpers** in `src/` to keep notebooks focused on concepts, not boilerplate.
- 🤖 A **LangGraph customer-support agent** capstone in `src/support_agent/`.
- 🧪 **Mock-based pytest tests** so you can validate changes without live API keys.
- 📚 **MkDocs documentation** with Mermaid diagrams for every concept and workflow.
- 🧹 A **collection cleanup script** (`tmp/cleanup_collections.py`) to reset databases between reruns.

The project targets **Python 3.12** and uses **[UV](https://docs.astral.sh/uv/)** for fast dependency management.

---

## ✨ What you'll build

| # | Skill | Description |
|---|---|---|
| 1 | 🌉 **Neo4j → HydraDB Bridge** | Compare graph-native retrieval and see why HydraDB simplifies context infrastructure. |
| 2 | 🧱 **5 Primitives** | Master documents, chunks, entities, relations, and metadata. |
| 3 | 🔍 **First RAG Pipeline** | Ingest engineering notes and query them with hybrid search. |
| 4 | 🕸️ **Context Graphs** | Follow implicit links across documents via graph traversal. |
| 5 | 🧠 **Personalized Memories** | Store per-user preferences and conversation history in isolated collections. |
| 6 | 🏢 **Multi-Collection Security** | Use databases + collections + metadata filters for tenant isolation. |
| 7 | 🔗 **LangChain & LangGraph** | Wrap HydraDB in a retriever, build a CRAG grader, and wire a state graph. |
| 8 | 🎓 **Capstone Agent** | Build an end-to-end customer-support agent with knowledge + memory retrieval. |

---

## 🛠 Tech Stack

| Layer | Tool / Library |
|---|---|
| **Language** | Python 3.12 |
| **Package Manager** | [UV](https://docs.astral.sh/uv/) |
| **Project Config** | `pyproject.toml` (PEP 621) |
| **Core SDK** | `hydradb-sdk` v2 (`from hydra_db import HydraDB`) |
| **LLM Framework** | LangChain + LangChain-OpenAI + LangGraph |
| **Notebooks** | JupyterLab + ipykernel |
| **Docs Site** | MkDocs + Material |
| **Testing** | pytest + unittest.mock |
| **Environment** | python-dotenv |
| **Notebook Hygiene** | nbstripout |

### 🔑 Required External Services

- **[HydraDB](https://hydradb.com)** — API key via `HYDRA_DB_API_KEY`.
- **[OpenAI](https://platform.openai.com)** — API key via `OPENAI_API_KEY`.
- **[LangSmith](https://smith.langchain.com)** *(optional, tracing)* — `LANGCHAIN_API_KEY`, `LANGCHAIN_TRACING_V2=true`, `LANGCHAIN_PROJECT=hydradb-udemy-module`.

---

## 📁 Repository Structure

```text
hydradb-udemy-module/
│
├── 📓 notebooks/                      # One notebook per video lesson
│   ├── 00_bridge_neo4j_to_hydradb.ipynb
│   ├── 01_introduction_to_hydradb.ipynb
│   ├── 02_core_concepts_five_primitives.ipynb
│   ├── 03_first_rag_pipeline.ipynb
│   ├── 04_context_graphs.ipynb
│   ├── 05_personalized_rag_memories.ipynb
│   ├── 06_multi_collection_metadata_filtering.ipynb
│   ├── 07_langchain_langgraph_integration.ipynb
│   └── 08_capstone_customer_support_agent.ipynb
│
├── 🐍 src/                            # Shared Python code
│   ├── hydradb_helpers.py             # Polling wrappers, ingestion, cleanup helpers
│   ├── hydradb_retriever.py           # LangChain retriever for HydraDB
│   └── support_agent/                 # Capstone LangGraph package
│       ├── __init__.py
│       ├── graph.py
│       ├── nodes.py
│       └── ingest.py
│
├── 🧪 tests/                          # pytest smoke tests
│   └── test_helpers.py
│
├── 📂 data/                           # Sample datasets
│   ├── knowledge/                     # Product docs & engineering notes
│   ├── memories/                      # User preference & conversation samples
│   ├── acme_project/                  # Notebook 03/04 sample data
│   └── capstone/                      # Customer tickets & chat logs for notebook 08
│
├── 📚 docs/                           # MkDocs source
│   ├── assets/
│   ├── concepts/
│   ├── notebooks/
│   ├── reference/
│   ├── workflows/
│   ├── getting-started.md
│   ├── index.md
│   ├── instructor-notes.md
│   └── troubleshooting.md
│
├── 👨‍🏫 instructor-notes/              # Lecture guides mapped to each notebook
│   ├── 00_bridge_neo4j_to_hydradb.md
│   ├── 01_introduction_to_hydradb.md
│   ├── ...
│   └── 08_capstone_customer_support_agent.md
│
├── 🧹 tmp/                            # Scratch scripts & cleanup utilities
│   ├── cleanup_collections.py         # ⭐ Empty collections between reruns
│   ├── cleanup_dbs.py                 # Delete entire demo databases
│   └── ...
│
├── ⚙️ Configuration files
│   ├── pyproject.toml                 # Project metadata & dependencies
│   ├── requirements.txt               # Pinned pip export
│   ├── uv.lock                        # UV lockfile
│   ├── mkdocs.yml                     # Docs site config
│   ├── .env.example                   # Template for required secrets
│   ├── .python-version                # 3.12
│   └── check_db_connection.py         # Verify HydraDB connectivity
│
├── 🔒 .env                            # Your secrets (gitignored)
├── 📖 README.md                       # This file
└── 📝 AGENTS.md                       # Conventions for AI contributors
```

---

## 🚀 Quick Start

Follow these steps to get the project running locally.

### 1. Clone the repository

```bash
git clone https://github.com/sourangshupal/hydradb-udemy-module.git
cd hydradb-udemy-module
```

### 2. Install UV (if you don't have it)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. Install dependencies

```bash
uv sync
```

This creates/updates `.venv/` from `pyproject.toml` and `uv.lock`.

> 💡 **Prefer plain pip?**
> ```bash
> pip install -r requirements.txt
> ```

### 4. Set up environment variables

```bash
cp .env.example .env
```

Then edit `.env` and add your keys. See the [Environment Variables](#-environment-variables) section for details.

### 5. Verify your HydraDB connection

```bash
uv run python check_db_connection.py
```

This prints the active databases in your HydraDB account.

### 6. Run the tests

```bash
uv run pytest tests/ -q
```

The tests mock HydraDB and OpenAI, so they run without live credentials.

### 7. Start JupyterLab

```bash
uv run jupyter lab
```

Open the browser and start with `notebooks/01_introduction_to_hydradb.ipynb`.

> ⚠️ Notebooks assume the kernel working directory is the repository root (`hydradb-udemy-module/`).

---

## 🔐 Environment Variables

Create a `.env` file in the project root. It is already gitignored.

| Variable | Required? | Description |
|---|---|---|
| `HYDRA_DB_API_KEY` | ✅ **Required** | Your HydraDB API key. Get it from [hydradb.com](https://hydradb.com). |
| `OPENAI_API_KEY` | ✅ **Required** | Your OpenAI API key. Used by LLM calls in notebooks and the support agent. |
| `LANGCHAIN_API_KEY` | ❌ Optional | LangSmith API key for tracing. |
| `LANGCHAIN_TRACING_V2` | ❌ Optional | Set to `true` to enable LangSmith tracing. |
| `LANGCHAIN_PROJECT` | ❌ Optional | Project name in LangSmith. Default: `hydradb-udemy-module`. |

### Example `.env`

```bash
HYDRA_DB_API_KEY=your_hydradb_key_here
OPENAI_API_KEY=your_openai_key_here
LANGCHAIN_API_KEY=your_langsmith_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=hydradb-udemy-module
```

---

## 📓 Notebook Guide

Each notebook maps to one video in the Udemy module.

| Notebook | Video | Type | Description |
|---|---|---|---|
| `00_bridge_neo4j_to_hydradb.ipynb` | Better Alternatives to Neo4j | 🌉 Bridge | Side-by-side comparison of Neo4j vs HydraDB for graph RAG. |
| `01_introduction_to_hydradb.ipynb` | Introduction to HydraDB | 📚 Theory + Setup | What HydraDB is and how to set it up. |
| `02_core_concepts_five_primitives.ipynb` | Core Concepts — The 5 Primitives | 📚 Theory | Documents, chunks, entities, relations, metadata. |
| `03_first_rag_pipeline.ipynb` | Building Your First RAG Pipeline | 🛠 Hands-on | Ingest engineering notes and run hybrid retrieval. |
| `04_context_graphs.ipynb` | Context Graphs | 🛠 Hands-on | Use graph traversal to connect related chunks. |
| `05_personalized_rag_memories.ipynb` | Personalized RAG with Memories | 🛠 Hands-on | Per-user collections and memory types. |
| `06_multi_collection_metadata_filtering.ipynb` | Multi-Collection RAG & Metadata Filtering | 🛠 Hands-on | Tenant isolation with databases + collections + filters. |
| `07_langchain_langgraph_integration.ipynb` | Integrating with LangChain & LangGraph | 🛠 Hands-on | Retriever, CRAG grader, and state graph. |
| `08_capstone_customer_support_agent.ipynb` | Capstone: Customer Support Agent | 🎓 Project | End-to-end agent with knowledge + memory retrieval. |

### Running a notebook

```bash
uv run jupyter lab
# Open notebooks/03_first_rag_pipeline.ipynb and run cells top-to-bottom
```

---

## 🧹 Cleanup Report

When you run the notebooks multiple times, demo databases accumulate sources. Use the cleanup script to empty collections or entire databases.

> ⚠️ The script deletes sources, not the database itself. There is no direct "delete collection namespace" API in HydraDB v2, so the script lists every source and deletes it by ID.

### Commands

```bash
# Dry-run: see what would be deleted (safe)
uv run python tmp/cleanup_collections.py --database udemy_demo_db --dry-run

# Delete all sources in every collection of a database
uv run python tmp/cleanup_collections.py --database udemy_demo_db

# Delete only a specific collection
uv run python tmp/cleanup_collections.py --database udemy_demo_db --collection user_123

# Delete only knowledge sources
uv run python tmp/cleanup_collections.py --database udemy_demo_db --type knowledge

# Delete only memory sources
uv run python tmp/cleanup_collections.py --database udemy_demo_db --type memory
```

### Sample output

```text
Collection           Type       Deleted
----------------------------------------
ae_dana              memory     4
eng_sam              memory     3
gwetvrdrzh           knowledge  8
infer_demo_false     memory     1
infer_demo_true      memory     1

Cleanup complete.
```

The script:

- Reads `HYDRA_DB_API_KEY` from `.env`.
- Lists collections via `client.databases.collections(...)`.
- Handles HydraDB's eventually-consistent collections API by re-listing until nothing remains.
- Reads knowledge sources from `data.sources` and memories from `data.user_memories`.
- Batch-deletes sources via `client.context.delete(...)`.

### Delete entire databases

If you want to delete whole databases instead of just emptying collections, use:

```bash
uv run python tmp/cleanup_dbs.py
```

---

## 🧪 Testing

All tests use `unittest.mock.MagicMock` and do **not** require live API keys.

```bash
# Run all tests
uv run pytest tests/ -q

# Run with verbose output
uv run pytest tests/ -v

# Run a specific test file
uv run pytest tests/test_helpers.py -q
```

### What is covered

- Database creation polling (success and timeout).
- Ingestion status polling (success, failed, errored).
- `build_context_string` formatting with graph paths.
- `HydraDBRetriever` graph-relation metadata.
- Collection cleanup helpers (pagination, dry-run, all/selected collections, memory `user_memories`, re-list loop).

---

## 📚 Documentation

The project ships with a full MkDocs site.

### Serve docs locally

```bash
uv run mkdocs serve
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000).

### Build the static site

```bash
uv run mkdocs build --strict
```

The built site is written to `site/` (gitignored).

### Docs structure

- `docs/concepts/` — Learn the five primitives before opening a notebook.
- `docs/notebooks/` — Per-notebook reference.
- `docs/workflows/` — Production patterns: ingestion, query, memory personalization, multi-customer security.
- `docs/reference/` — API reference for `hydradb_helpers`, `hydradb_retriever`, and `support_agent`.
- `docs/troubleshooting.md` — Fixes for common notebook errors.

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Data["📂 Sample Data"]
        K[data/knowledge]
        M[data/memories]
        C[data/capstone]
    end

    subgraph Notebooks["📓 Notebooks 00-08"]
        NB1[01-02 Setup & Concepts]
        NB2[03-06 RAG, Graphs, Memories, Multi-tenant]
        NB3[07-08 LangChain & Capstone Agent]
    end

    subgraph Code["🐍 Shared Code"]
        H[src/hydradb_helpers.py]
        R[src/hydradb_retriever.py]
        A[src/support_agent/]
    end

    subgraph External["☁️ External APIs"]
        HY[HydraDB]
        OA[OpenAI]
        LS[LangSmith]
    end

    K --> NB2
    M --> NB2
    C --> NB3
    H --> NB2
    H --> NB3
    R --> NB3
    A --> NB3
    NB2 --> HY
    NB3 --> HY
    NB3 --> OA
    NB3 -.-> LS
```

### Agent flow (capstone)

```mermaid
flowchart LR
    START([START]) --> RK[retrieve_knowledge]
    RK --> RM[retrieve_memory]
    RM --> GEN[generate]
    GEN --> END([END])
```

The capstone support agent:

1. Retrieves relevant product knowledge.
2. Retrieves customer-specific memories from a per-user collection.
3. Generates a personalized support response.

---

## 🔧 Troubleshooting

| Problem | Solution |
|---|---|
| `HYDRA_DB_API_KEY is not set` | Make sure `.env` exists and is loaded. The cleanup script and notebooks call `load_dotenv(override=True)`. |
| Database creation times out | HydraDB provisioning can take a few minutes. The helpers retry with `create_and_wait_for_database`. |
| `No collections found` after cleanup | Expected. Empty collections disappear from the API list. |
| Notebook imports fail | Ensure JupyterLab was started from the repo root and `src/` is on `sys.path`. |
| LangSmith traces missing | Verify `LANGCHAIN_TRACING_V2=true` and `LANGCHAIN_API_KEY` are set. |

For more fixes, see [`docs/troubleshooting.md`](docs/troubleshooting.md).

---

## 🤝 Contributing

This is a teaching repository. Contributions that improve clarity for students are welcome.

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/my-improvement`.
3. Make your changes.
4. Run tests: `uv run pytest tests/ -q`.
5. Strip notebook outputs before committing: `nbstripout notebooks/*.ipynb`.
6. Open a pull request.

Please keep changes focused and match the existing code style. See [`AGENTS.md`](AGENTS.md) for conventions.

---

## 📄 License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for details.

---

## 🙏 Acknowledgements

- [HydraDB](https://hydradb.com) for the context infrastructure and v2 Python SDK.
- [LangChain](https://langchain.com) and [LangGraph](https://langchain-ai.github.io/langgraph/) for the LLM framework.
- [OpenAI](https://openai.com) for the LLM models used in the notebooks.
- [UV](https://docs.astral.sh/uv/) and [Astral](https://astral.sh) for the blazing-fast Python tooling.

---

<div align="center">

**Happy learning! 🎓**

If you find this module useful, please consider leaving a review on Udemy and starring ⭐ the repo.

</div>
