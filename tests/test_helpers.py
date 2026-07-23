"""Smoke tests for src/hydradb_helpers.py.

These tests mock the HydraDB client so they run without a live account.
"""

from unittest.mock import MagicMock

import pytest
from hydra_db import HydraDB

from src.hydradb_helpers import (
    build_context_string,
    create_and_wait_for_database,
    ingest_and_wait,
)
from src.hydradb_retriever import HydraDBRetriever


def _make_infra(ready: bool = True):
    """Build a mocked databases.status response."""
    status = MagicMock()
    status.data.infra.scheduler_status = ready
    status.data.infra.graph_status = ready
    status.data.infra.vectorstore_status.knowledge = ready
    status.data.infra.vectorstore_status.memories = ready
    return status


def test_create_and_wait_for_database_success():
    client = MagicMock()
    client.databases.create = MagicMock()
    client.databases.status.side_effect = [
        _make_infra(False),
        _make_infra(True),
    ]

    create_and_wait_for_database(
        client,
        "demo_db",
        poll_interval=0.01,
        max_retries=5,
    )

    assert client.databases.create.called
    assert client.databases.status.call_count == 2


def test_create_and_wait_for_database_timeout():
    client = MagicMock()
    client.databases.create = MagicMock()
    client.databases.status.return_value = _make_infra(False)

    with pytest.raises(TimeoutError):
        create_and_wait_for_database(
            client,
            "demo_db",
            poll_interval=0.01,
            max_retries=2,
        )


def test_ingest_and_wait_success():
    client = MagicMock()

    ingest_result = MagicMock()
    ingest_result.data.results = [MagicMock(id="doc-1")]
    client.context.ingest.return_value = ingest_result

    status_result = MagicMock()
    status_result.data.statuses = [
        MagicMock(id="doc-1", indexing_status="completed")
    ]
    client.context.status.return_value = status_result

    ids = ingest_and_wait(
        client,
        "demo_db",
        "knowledge",
        {"documents": []},
        poll_interval=0.01,
        max_retries=5,
    )

    assert ids == ["doc-1"]
    client.context.ingest.assert_called_once()


def test_ingest_and_wait_error():
    client = MagicMock()

    ingest_result = MagicMock()
    ingest_result.data.results = [MagicMock(id="doc-1")]
    client.context.ingest.return_value = ingest_result

    status_result = MagicMock()
    status_result.data.statuses = [
        MagicMock(id="doc-1", indexing_status="failed")
    ]
    client.context.status.return_value = status_result

    with pytest.raises(RuntimeError, match="Indexing failed"):
        ingest_and_wait(
            client,
            "demo_db",
            "knowledge",
            {"documents": []},
            poll_interval=0.01,
            max_retries=2,
        )


def test_build_context_string_with_graph():
    result = {
        "data": {
            "chunks": [
                {
                    "chunk_uuid": "c1",
                    "source_title": "doc.md",
                    "chunk_content": "Service A depends on Service B.",
                    "relevancy_score": 1.0,
                }
            ],
            "graph_context": {
                "query_paths": [
                    {
                        "triplets": [
                            {
                                "source": {"name": "Service A"},
                                "target": {"name": "Service B"},
                                "relation": {
                                    "canonical_predicate": "DEPENDS_ON",
                                    "context": "runtime dependency",
                                },
                            }
                        ]
                    }
                ],
                "chunk_id_to_group_ids": {"c1": ["g1"]},
                "chunk_relations": [
                    {
                        "group_id": "g1",
                        "triplets": [
                            {
                                "source": {"name": "Service A"},
                                "target": {"name": "Service B"},
                                "relation": {
                                    "canonical_predicate": "DEPENDS_ON",
                                    "context": "runtime dependency",
                                },
                            }
                        ],
                    }
                ],
            },
        }
    }

    text = build_context_string(result)
    assert "Service A" in text
    assert "DEPENDS_ON" in text
    assert "Service B" in text
    assert "=== ENTITY PATHS ===" in text


def test_hydradb_retriever_populates_graph_relations():
    client = MagicMock(spec=HydraDB)

    chunk = MagicMock(
        chunk_uuid="c1",
        source_title="doc.md",
        chunk_content="Service A depends on Service B.",
        relevancy_score=1.0,
    )
    matching_rel = MagicMock(group_id="g1")
    other_rel = MagicMock(group_id="g2")
    graph_context = MagicMock(
        chunk_id_to_group_ids={"c1": ["g1"]},
        chunk_relations=[matching_rel, other_rel],
    )
    data = MagicMock(chunks=[chunk], graph_context=graph_context)
    client.query.return_value = MagicMock(data=data)

    retriever = HydraDBRetriever(client=client, database="demo_db")
    docs = retriever._get_relevant_documents("what depends on B?")

    assert len(docs) == 1
    assert docs[0].metadata["graph_relations"] == [matching_rel]
