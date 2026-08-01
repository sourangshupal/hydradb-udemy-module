# HydraDB Udemy Module

Welcome to the companion documentation for **Beyond Traditional RAG: Building Context-Aware AI with HydraDB**.

This site explains every concept, notebook, source module, and workflow using visual Mermaid diagrams. Use it as a quick reference before or after watching each video.

## What you will build

A complete HydraDB-powered course module:

```mermaid
flowchart LR
    A[01 — Intro & Setup] --> B[02 — 5 Primitives]
    B --> C[03 — First RAG Pipeline]
    C --> D[04 — Context Graphs]
    D --> E[05 — Personalized Memories]
    E --> F[06 — Multi-Collection]
    F --> G[07 — LangChain & LangGraph]
    G --> H[08 — Capstone Agent]
    Z[00 — Neo4j Bridge] -.-> A
```

## Repository layout

```mermaid
flowchart TB
    subgraph Code
        SRC[src/ helpers, retriever, agent]
        TESTS[tests/]
    end
    subgraph Content
        NB[notebooks/ 00-08]
        DATA[data/ product docs, memories, capstone]
    end
    subgraph Docs
        DOCS[docs/ this site]
    end
    Content --> NB
    Code --> SRC
    DOCS --> Content
    DOCS --> Code
```

## Video map

| Notebook | Video | Type | Existing course connection |
|---|---|---|---|
| `00` | Better Alternatives to Neo4j | Bridge | After Section 26 |
| `01` | Introduction to HydraDB | Theory + Setup | Sections 1-3 |
| `02` | Core Concepts — The 5 Primitives | Theory | Sections 6-7, 26 |
| `03` | Building Your First RAG Pipeline | Hands-on | Sections 5, 7, 9 |
| `04` | Context Graphs | Hands-on | Section 26 |
| `05` | Personalized RAG with Memories | Hands-on | Section 20 |
| `06` | Multi-Collection RAG & Metadata Filtering | Hands-on | NEW |
| `07` | Integrating with LangChain & LangGraph | Hands-on | Sections 13-17 |
| `08` | Capstone: Customer Support Agent | Project | Entire course |

## Instructor notes

If you are teaching this material, see the [Instructor Notes](instructor-notes.md) section for lecture-ready guides that accompany every notebook.

## Next steps

- [Getting Started](getting-started.md) — install dependencies, check your HydraDB connection, and run the docs locally.
- [Troubleshooting](troubleshooting.md) — fixes for the most common notebook errors.
- [Concepts](concepts/index.md) — learn the five primitives before opening a notebook.
- [Instructor Notes](instructor-notes.md) — lecture guides, Mermaid diagrams, and discussion prompts for live teaching.
