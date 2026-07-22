"""One-time ingestion script for the capstone support agent."""

from __future__ import annotations

import json
from pathlib import Path

from hydra_db import HydraDB

from src.hydradb_helpers import (
    create_and_wait_for_database,
    ingest_and_wait,
    ingest_directory,
)


def ingest_capstone(
    client: HydraDB,
    database: str,
    data_root: str | Path = "data/capstone",
) -> None:
    """Ingest capstone product docs, tickets, and chat logs."""
    data_root = Path(data_root)
    create_and_wait_for_database(client, database)

    # Knowledge: product docs
    ingest_directory(
        client,
        database=database,
        path=data_root / "product_docs",
        type_="knowledge",
    )

    # Memories: customer tickets and chat logs, one collection per customer
    for folder in ["customer_tickets", "chat_logs"]:
        for json_file in sorted((data_root / folder).glob("*.json")):
            collection = json_file.stem
            raw = json.loads(json_file.read_text())
            memories = raw.get("memories", [])
            ingest_and_wait(
                client,
                database=database,
                type_="memory",
                payload={"memories": json.dumps(memories)},
                collection=collection,
            )


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv(override=True)
    client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
    ingest_capstone(client, database="capstone_support")
