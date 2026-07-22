"""LangGraph StateGraph definition for the capstone support agent."""

from __future__ import annotations

from typing import TypedDict

from hydra_db import HydraDB
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from src.support_agent.nodes import generate, retrieve_knowledge, retrieve_memory


class SupportState(TypedDict):
    question: str
    customer_db: str
    user_collection: str
    knowledge_context: str
    memory_context: str
    answer: str


def build_support_agent(client: HydraDB, llm: BaseChatModel):
    """Compile and return the support-agent LangGraph."""
    builder = StateGraph(SupportState)
    builder.add_node(
        "retrieve_knowledge", lambda state: retrieve_knowledge(state, client)
    )
    builder.add_node(
        "retrieve_memory", lambda state: retrieve_memory(state, client)
    )
    builder.add_node("generate", lambda state: generate(state, llm))

    builder.add_edge(START, "retrieve_knowledge")
    builder.add_edge("retrieve_knowledge", "retrieve_memory")
    builder.add_edge("retrieve_memory", "generate")
    builder.add_edge("generate", END)

    return builder.compile()
