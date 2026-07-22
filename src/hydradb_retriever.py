"""LangChain retriever backed by HydraDB."""

from __future__ import annotations

from typing import Any

from hydra_db import HydraDB
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from pydantic import ConfigDict, Field


class HydraDBRetriever(BaseRetriever):
    """Retrieve LangChain `Document` objects from a HydraDB database."""

    client: HydraDB = Field(...)
    database: str = Field(...)
    collection: str | None = Field(default=None)
    query_type: str = Field(default="knowledge")
    query_by: str = Field(default="hybrid")
    mode: str = Field(default="thinking")
    graph_context: bool = Field(default=True)
    metadata_filters: dict[str, Any] | None = Field(default=None)
    max_results: int = Field(default=10)

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun | None = None,
    ) -> list[Document]:
        result = self.client.query(
            database=self.database,
            collection=self.collection,
            query=query,
            type=self.query_type,
            query_by=self.query_by,
            mode=self.mode,
            graph_context=self.graph_context,
            metadata_filters=self.metadata_filters,
            max_results=self.max_results,
        )
        data = result.data
        chunks = getattr(data, "chunks", []) or []
        graph_context = getattr(data, "graph_context", None) or {}
        chunk_id_to_group_ids = getattr(graph_context, "chunk_id_to_group_ids", {}) or {}
        chunk_relations = getattr(graph_context, "chunk_relations", []) or []

        docs: list[Document] = []
        for chunk in chunks:
            chunk_uuid = getattr(chunk, "chunk_uuid", "")
            group_ids = getattr(chunk_id_to_group_ids, chunk_uuid, [])
            relevant = [
                rel for rel in chunk_relations if getattr(rel, "group_id", None) in group_ids
            ]
            metadata = {
                "source_title": getattr(chunk, "source_title", ""),
                "chunk_uuid": chunk_uuid,
                "relevancy_score": getattr(chunk, "relevancy_score", 0.0),
                "graph_relations": relevant,
            }
            docs.append(
                Document(
                    page_content=getattr(chunk, "chunk_content", ""),
                    metadata=metadata,
                )
            )
        return docs
