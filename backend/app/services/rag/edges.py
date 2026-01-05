"""
Graph Edges
Conditional edge functions for the Corrective RAG (CRAG) LangGraph workflow
"""

from typing import Literal
from app.services.rag.state import GraphState
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


def decide_to_rewrite(state: GraphState) -> Literal["rewrite", "web_search", "generate"]:
    """
    CRAG Decision: Rewrite query, do web search, or proceed to generation

    Based on:
    - Number of relevant documents
    - Retrieval count (avoid infinite loops)
    - Web search availability
    - Force web search flag (user toggle)
    """
    filtered_docs = state.get("filtered_documents", [])
    retrieval_count = state.get("retrieval_count", 0)
    web_search_needed = state.get("web_search_needed", False)
    force_web_search = state.get("force_web_search", False)

    # If user forced web search, always do web search (alongside docs)
    if force_web_search:
        logger.info("Decision: web search (user enabled)")
        return "web_search"

    # If we have enough relevant documents, generate
    if len(filtered_docs) >= 2:
        logger.info("Decision: generate (enough documents)")
        return "generate"

    # If first attempt and few docs, try rewriting
    if retrieval_count == 1 and len(filtered_docs) < 2:
        logger.info("Decision: rewrite query (first attempt, few docs)")
        return "rewrite"

    # If we've already rewritten and still few docs, try web search
    if retrieval_count >= 2 and web_search_needed:
        logger.info("Decision: web search (rewrite didn't help)")
        return "web_search"

    # Fallback: generate with what we have
    logger.info("Decision: generate (fallback)")
    return "generate"


def decide_after_rewrite(state: GraphState) -> Literal["retrieve", "web_search"]:
    """
    After rewriting, decide whether to retrieve again or web search
    """
    retrieval_count = state.get("retrieval_count", 0)

    if retrieval_count < 2:
        logger.info("Decision: retrieve again with rewritten query")
        return "retrieve"

    logger.info("Decision: web search (max retrieval reached)")
    return "web_search"


def decide_web_search(state: GraphState) -> Literal["web_search", "generate"]:
    """
    Decide whether to perform web search

    Based on:
    - web_search_needed flag
    - Number of filtered documents
    """
    web_search_needed = state.get("web_search_needed", False)
    filtered_docs = state.get("filtered_documents", [])

    if web_search_needed and len(filtered_docs) < 2:
        logger.info("Decision: web search needed")
        return "web_search"

    logger.info("Decision: skip web search")
    return "generate"


def should_continue_retrieval(state: GraphState) -> Literal["retrieve", "end"]:
    """
    Decide if we should do another retrieval iteration
    """
    retrieval_count = state.get("retrieval_count", 0)
    rewritten = state.get("rewritten_question")

    if rewritten and retrieval_count < 2:
        logger.info("Decision: continue retrieval with rewritten query")
        return "retrieve"

    return "end"
