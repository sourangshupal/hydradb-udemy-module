# Getting Started

## Clone and enter the module folder

```bash
cd hydradb-udemy-module
```

## Install dependencies with UV

```bash
uv sync
```

## Set up environment variables

```bash
cp .env.example .env
# Edit .env and add your keys
```

## Check your HydraDB connection

```bash
uv run python check_db_connection.py
```

This prints the active databases in your account and confirms the demo databases are ready.

## Run the tests

```bash
uv run pytest tests/ -q
```

The tests mock HydraDB and OpenAI, so they do not require live credentials.

## Start Jupyter

```bash
uv run jupyter lab
```

## Serve this documentation locally

```bash
uv run mkdocs serve
```

Then open `http://127.0.0.1:8000`.

## Build the static site

```bash
uv run mkdocs build --strict
```

The built site is written to `site/` (ignored by git).

```mermaid
flowchart LR
    A[Clone repo] --> B[uv sync]
    B --> C[Copy .env]
    C --> D[uv run python check_db_connection.py]
    D --> E{What do you want?}
    E -->|Run notebooks| F[uv run jupyter lab]
    E -->|Read docs| G[uv run mkdocs serve]
    E -->|Ship docs| H[uv run mkdocs build]
    E -->|Run tests| I[uv run pytest tests/ -q]
```

## Teaching the module

If you are teaching this material, see the [Instructor Notes](instructor-notes.md) for lecture-ready guides that map to every notebook.
