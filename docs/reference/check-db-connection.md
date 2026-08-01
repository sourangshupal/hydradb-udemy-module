# `check_db_connection.py`

A small standalone script that verifies your HydraDB API key works and lists the active databases in your account. Useful as a sanity check before running the notebooks.

## What it does

1. Loads `.env` from the project root.
2. Checks that `HYDRA_DB_API_KEY` is set.
3. Connects to HydraDB and calls `client.databases.list()`.
4. Prints every active database.
5. Polls the readiness of the demo databases created by the notebooks:
   - `neo4j_bridge_demo`
   - `udemy_intro_db`
   - `udemy_demo_db`
   - `customer_a`
   - `customer_b`
   - `capstone_support`

## Run it

```bash
uv run python check_db_connection.py
```

## Example output

```
Connecting to HydraDB...

Connection OK. Active databases (8):
  - capstone_support
  - customer_a
  - customer_b
  - neo4j_bridge_demo
  - udemy_demo_db
  - udemy_intro_db
  ...

Demo database readiness:
  neo4j_bridge_demo         ready
  udemy_intro_db            ready
  udemy_demo_db             ready
  customer_a                ready
  customer_b                ready
  capstone_support          ready
```

## When to use it

- Right after copying `.env.example` to `.env` and adding your key.
- Before a teaching session, to confirm demo databases are provisioned.
- After deleting databases, to confirm they are gone.

## Source

The script lives at [`check_db_connection.py`](https://github.com/sourangshupal/hydradb-udemy-module/blob/main/check_db_connection.py) in the repository root.
