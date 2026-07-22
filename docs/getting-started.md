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
    C --> D{What do you want?}
    D -->|Run notebooks| E[uv run jupyter lab]
    D -->|Read docs| F[uv run mkdocs serve]
    D -->|Ship docs| G[uv run mkdocs build]
```
