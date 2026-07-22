"""LangGraph nodes for the capstone support agent."""

from __future__ import annotations

from hydra_db import HydraDB
from hydra_db.helpers import build_string
from langchain_core.language_models.chat_models import BaseChatModel


def retrieve_knowledge(state: dict, client: HydraDB) -> dict:
    """Retrieve product documentation context."""
    result = client.query(
        database=state["customer_db"],
        query=state["question"],
        type="knowledge",
        query_by="hybrid",
        mode="thinking",
        graph_context=True,
        max_results=10,
    )
    return {"knowledge_context": build_string(result)}


def retrieve_memory(state: dict, client: HydraDB) -> dict:
    """Retrieve customer-specific memory context."""
    result = client.query(
        database=state["customer_db"],
        collection=state["user_collection"],
        query=state["question"],
        type="memory",
        query_by="hybrid",
        mode="thinking",
        max_results=5,
    )
    return {"memory_context": build_string(result)}


def generate(state: dict, llm: BaseChatModel) -> dict:
    """Generate an answer from knowledge and memory context."""
    prompt = f"""You are a senior customer support agent for Acme Cloud.
Use the product documentation and the customer's history to answer.

Product documentation:
{state['knowledge_context']}

Customer history:
{state['memory_context']}

Question: {state['question']}
Answer:"""
    response = llm.invoke(prompt)
    return {"answer": response.content}
