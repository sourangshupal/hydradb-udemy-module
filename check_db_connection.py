"""Quick health check for the HydraDB connection and list active databases.

This script reads `.env` from the same directory, connects to HydraDB,
and prints the active databases (i.e. the ones created by the notebooks).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from hydra_db import HydraDB

ROOT = Path(__file__).resolve().parent
load_dotenv(override=True, dotenv_path=ROOT / ".env")


def main() -> int:
    required = {"HYDRA_DB_API_KEY"}
    missing = required - set(os.environ)
    if missing:
        print(f"Missing environment variables: {missing}")
        print(f"Make sure {ROOT / '.env'} exists and is filled in.")
        return 1

    print("Connecting to HydraDB...")
    client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])

    try:
        response = client.databases.list()
    except Exception as exc:
        print(f"ERROR: could not list databases: {type(exc).__name__}: {exc}")
        return 1

    databases = response.data.databases if response.data else []
    print(f"\nConnection OK. Active databases ({len(databases)}):")
    for db in databases:
        name = db.name if hasattr(db, "name") else db
        print(f"  - {name}")

    # Optional: show readiness of known demo databases.
    known_demo_dbs = [
        "neo4j_bridge_demo",
        "udemy_intro_db",
        "udemy_demo_db",
        "customer_a",
        "customer_b",
        "capstone_support",
    ]
    print("\nDemo database readiness:")
    for db_name in known_demo_dbs:
        try:
            status = client.databases.status(database=db_name)
            infra = status.data.infra
            ready = (
                infra.scheduler_status
                and infra.graph_status
                and infra.vectorstore_status.knowledge
                and infra.vectorstore_status.memories
            )
            print(f"  {db_name:25} {'ready' if ready else 'not ready'}")
        except Exception as exc:
            print(f"  {db_name:25} error ({type(exc).__name__})")

    return 0


if __name__ == "__main__":
    sys.exit(main())
