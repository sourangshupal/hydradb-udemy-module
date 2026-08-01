"""Smoke tests for src/hydradb_helpers.py.

These tests mock the HydraDB client so they run without a live account.
"""

from unittest.mock import MagicMock

import pytest
from hydra_db import HydraDB

from src.hydradb_helpers import (
    build_context_string,
    cleanup_collections,
    create_and_wait_for_database,
    ingest_and_wait,
    list_collection_sources,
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


def test_ingest_and_wait_passes_collection_to_status():
    client = MagicMock()

    ingest_result = MagicMock()
    ingest_result.data.results = [MagicMock(id="doc-1")]
    client.context.ingest.return_value = ingest_result

    status_result = MagicMock()
    status_result.data.statuses = [
        MagicMock(id="doc-1", indexing_status="completed")
    ]
    client.context.status.return_value = status_result

    ingest_and_wait(
        client,
        "demo_db",
        "memory",
        {"memories": []},
        collection="user_42",
        poll_interval=0.01,
        max_retries=2,
    )

    client.context.status.assert_called_once_with(
        database="demo_db",
        ids=["doc-1"],
        collection="user_42",
    )


def test_ingest_and_wait_treats_errored_as_failure():
    client = MagicMock()

    ingest_result = MagicMock()
    ingest_result.data.results = [MagicMock(id="doc-1")]
    client.context.ingest.return_value = ingest_result

    status_result = MagicMock()
    status_result.data.statuses = [
        MagicMock(id="doc-1", indexing_status="errored")
    ]
    client.context.status.return_value = status_result

    with pytest.raises(RuntimeError, match="Indexing failed"):
        ingest_and_wait(
            client,
            "demo_db",
            "memory",
            {"memories": []},
            collection="user_42",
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


def test_list_collection_sources_paginates():
    client = MagicMock()
    client.context.list.side_effect = [
        MagicMock(
            data=MagicMock(
                sources=[{"id": "a"}, {"id": "b"}],
                pagination=MagicMock(has_next=True),
            )
        ),
        MagicMock(
            data=MagicMock(
                sources=[{"id": "c"}],
                pagination=MagicMock(has_next=False),
            )
        ),
    ]

    ids = list_collection_sources(client, "db", "coll", "knowledge", page_size=2)

    assert ids == ["a", "b", "c"]
    assert client.context.list.call_count == 2
    client.context.list.assert_any_call(
        database="db",
        collection="coll",
        type="knowledge",
        page=1,
        page_size=2,
    )


def test_cleanup_collections_deletes_all_collections_and_types():
    client = MagicMock()
    client.databases.collections.return_value = MagicMock(
        data=MagicMock(collections=["coll-a", "coll-b"])
    )
    client.context.list.side_effect = [
        # coll-a knowledge
        MagicMock(
            data=MagicMock(
                sources=[{"id": "k1"}],
                pagination=MagicMock(has_next=False),
            )
        ),
        # coll-a memory (SDK uses user_memories/memory_id)
        MagicMock(
            data=MagicMock(
                user_memories=[{"memory_id": "m1"}, {"memory_id": "m2"}],
                pagination=MagicMock(has_next=False),
            )
        ),
        # coll-b knowledge
        MagicMock(
            data=MagicMock(
                sources=[],
                pagination=MagicMock(has_next=False),
            )
        ),
        # coll-b memory
        MagicMock(
            data=MagicMock(
                user_memories=[{"memory_id": "m3"}],
                pagination=MagicMock(has_next=False),
            )
        ),
    ]

    summary = cleanup_collections(client, "db", page_size=10, max_iterations=1)

    assert summary == {
        "coll-a": {"knowledge": 1, "memory": 2},
        "coll-b": {"knowledge": 0, "memory": 1},
    }
    client.context.delete.assert_any_call(
        database="db",
        collection="coll-a",
        ids=["k1"],
        type="knowledge",
    )
    client.context.delete.assert_any_call(
        database="db",
        collection="coll-a",
        ids=["m1", "m2"],
        type="memory",
    )
    client.context.delete.assert_any_call(
        database="db",
        collection="coll-b",
        ids=["m3"],
        type="memory",
    )


def test_list_collection_sources_reads_memory_user_memories():
    client = MagicMock()
    client.context.list.return_value = MagicMock(
        data=MagicMock(
            user_memories=[{"memory_id": "m1"}, {"memory_id": "m2"}],
            pagination=MagicMock(has_next=False),
        )
    )

    ids = list_collection_sources(client, "db", "coll", "memory")

    assert ids == ["m1", "m2"]


def test_cleanup_collections_selected_collection_only():
    client = MagicMock()
    client.context.list.return_value = MagicMock(
        data=MagicMock(
            sources=[{"id": "x"}],
            pagination=MagicMock(has_next=False),
        )
    )

    summary = cleanup_collections(
        client,
        "db",
        collections=["only-me"],
        types=("knowledge",),
    )

    assert summary == {"only-me": {"knowledge": 1}}
    client.databases.collections.assert_not_called()
    client.context.delete.assert_called_once_with(
        database="db",
        collection="only-me",
        ids=["x"],
        type="knowledge",
    )


def test_cleanup_collections_dry_run_does_not_delete():
    client = MagicMock()
    client.databases.collections.return_value = MagicMock(
        data=MagicMock(collections=["coll"])
    )
    client.context.list.return_value = MagicMock(
        data=MagicMock(
            sources=[{"id": "a"}],
            pagination=MagicMock(has_next=False),
        )
    )

    summary = cleanup_collections(client, "db", dry_run=True)

    assert summary == {"coll": {"knowledge": 1, "memory": 1}}
    client.context.delete.assert_not_called()


def test_cleanup_collections_loops_until_no_more_collections():
    client = MagicMock()
    client.databases.collections.side_effect = [
        MagicMock(data=MagicMock(collections=["coll-a"])),
        MagicMock(data=MagicMock(collections=["coll-b"])),
        MagicMock(data=MagicMock(collections=[])),
    ]
    client.context.list.side_effect = [
        MagicMock(
            data=MagicMock(
                sources=[{"id": "k1"}],
                pagination=MagicMock(has_next=False),
            )
        ),
        MagicMock(
            data=MagicMock(
                sources=[{"id": "k2"}],
                pagination=MagicMock(has_next=False),
            )
        ),
    ]

    summary = cleanup_collections(
        client,
        "db",
        types=("knowledge",),
        poll_interval=0,
    )

    assert summary == {
        "coll-a": {"knowledge": 1},
        "coll-b": {"knowledge": 1},
    }
    assert client.databases.collections.call_count == 3


def test_cleanup_collections_returns_empty_when_no_collections():
    client = MagicMock()
    client.databases.collections.return_value = MagicMock(
        data=MagicMock(collections=[])
    )

    summary = cleanup_collections(client, "db")

    assert summary == {}
