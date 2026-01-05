"""
Graph Nodes
Node functions for the Corrective RAG (CRAG) LangGraph workflow
"""

from typing import Dict, List
from app.services.rag.state import GraphState
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class GraphNodes:
    """
    Node functions for the CRAG workflow

    Each node takes state and returns updated state
    """

    def __init__(self, milvus_service, embedding_service, llm_service, web_search_service=None):
        self.milvus = milvus_service
        self.embedding = embedding_service
        self.llm = llm_service
        self.web_search_svc = web_search_service  # Renamed to avoid conflict with method

    async def retrieve(self, state: GraphState) -> Dict:
        """
        Retrieve relevant documents from Milvus

        Input: question, notebook_id
        Output: documents
        """
        logger.info("--- RETRIEVE NODE ---")

        question = state.get("rewritten_question") or state["question"]
        notebook_id = state["notebook_id"]

        logger.info(f"Searching for notebook_id: {notebook_id}")
        logger.info(f"Query: {question[:100]}...")

        # Generate query embedding
        query_embedding = await self.embedding.embed_query(question)

        # Search Milvus
        documents = await self.milvus.search(
            query_embedding=query_embedding,
            notebook_id=notebook_id,
            top_k=5
        )

        retrieval_count = state.get("retrieval_count", 0) + 1

        logger.info(f"Retrieved {len(documents)} documents")

        return {
            "documents": documents,
            "steps": ["retrieve"],
            "retrieval_count": retrieval_count
        }

    async def grade_documents(self, state: GraphState) -> Dict:
        """
        Grade retrieved documents for relevance

        Input: documents, question
        Output: filtered_documents, web_search_needed
        """
        logger.info("--- GRADE DOCUMENTS NODE ---")

        question = state["question"]
        documents = state.get("documents", [])

        if not documents:
            return {
                "filtered_documents": [],
                "web_search_needed": True,
                "steps": ["grade_documents"]
            }

        # Use LLM to grade relevance
        doc_texts = [d.get("text", "") for d in documents]
        relevance_scores = await self.llm.grade_documents(question, doc_texts)

        # Filter relevant documents
        filtered = [
            doc for doc, is_relevant in zip(documents, relevance_scores)
            if is_relevant
        ]

        # Decide if web search is needed
        web_search_needed = len(filtered) < 2

        logger.info(f"Filtered to {len(filtered)} relevant documents")

        return {
            "filtered_documents": filtered,
            "web_search_needed": web_search_needed,
            "steps": ["grade_documents"]
        }

    async def rewrite_query(self, state: GraphState) -> Dict:
        """
        Rewrite the query for better retrieval

        Input: question
        Output: rewritten_question
        """
        logger.info("--- REWRITE QUERY NODE ---")

        question = state["question"]

        # Rewrite using LLM
        rewritten = await self.llm.rewrite_query(question)

        logger.info(f"Rewritten query: {rewritten}")

        return {
            "rewritten_question": rewritten,
            "steps": ["rewrite_query"]
        }

    async def web_search(self, state: GraphState) -> Dict:
        """
        Perform web search using Tavily for additional information

        Input: question
        Output: web_results, web_sources
        """
        logger.info("--- WEB SEARCH NODE (Tavily) ---")

        if not self.web_search_svc or not self.web_search_svc.is_enabled():
            logger.warning("Web search service not configured or disabled")
            return {
                "web_results": [],
                "web_sources": [],
                "used_web_search": False,
                "steps": ["web_search_skipped"]
            }

        question = state.get("rewritten_question") or state["question"]

        # Limit query length for Tavily (max 400 chars)
        if len(question) > 380:
            question = state["question"][:380]  # Use original question if rewritten is too long

        # Search the web using Tavily
        search_result = await self.web_search_svc.search(question, max_results=5)

        if search_result.get("error"):
            logger.warning(f"Web search failed: {search_result.get('error')}")
            return {
                "web_results": [],
                "web_sources": [],
                "used_web_search": False,
                "steps": ["web_search_failed"]
            }

        # Format results for RAG context
        web_results = []
        web_sources = []

        for result in search_result.get("results", []):
            # For RAG context
            web_results.append({
                "text": f"{result.get('title', '')}\n\n{result.get('content', '')}",
                "source_type": "web"
            })

            # For UI display
            web_sources.append({
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "content": result.get("content", "")[:300],  # Preview
                "score": result.get("score", 0)
            })

        logger.info(f"Found {len(web_results)} web results from Tavily")

        return {
            "web_results": web_results,
            "web_sources": web_sources,
            "used_web_search": True,
            "steps": ["web_search"]
        }

    async def generate(self, state: GraphState) -> Dict:
        """
        Generate final answer using LLM with CRAG approach

        Input: question, filtered_documents, web_results, chat_history
        Output: answer, sources, web_sources
        """
        logger.info("--- GENERATE NODE (CRAG) ---")

        question = state["question"]
        documents = state.get("filtered_documents", [])
        web_results = state.get("web_results", [])
        web_sources = state.get("web_sources", [])
        chat_history = state.get("chat_history", [])
        used_web_search = state.get("used_web_search", False)

        # Build context from documents
        context_parts = []
        sources_dict = {}  # Group by document_id to avoid duplicates

        if documents:
            context_parts.append("=== Thông tin từ tài liệu của bạn ===")
            for doc in documents:
                context_parts.append(doc.get("text", ""))

                # Group sources by document_id (deduplicate)
                doc_id = doc.get("document_id", "")
                if doc_id and doc_id not in sources_dict:
                    sources_dict[doc_id] = {
                        "document_id": doc_id,
                        "filename": doc.get("filename", ""),
                        "chunk_index": doc.get("chunk_index", 0),
                        "text_preview": doc.get("text", "")[:200],
                        "relevance_score": doc.get("score", 0),
                        "source_type": "document"
                    }
                elif doc_id in sources_dict:
                    # Update with higher relevance score if found
                    if doc.get("score", 0) > sources_dict[doc_id]["relevance_score"]:
                        sources_dict[doc_id]["relevance_score"] = doc.get("score", 0)

        # Convert to list
        sources = list(sources_dict.values())

        # Add web results to context if available
        if web_results:
            context_parts.append("\n\n=== Thông tin bổ sung từ web ===")
            for result in web_results:
                context_parts.append(result.get("text", ""))

        context = "\n\n".join(context_parts)

        # Determine response style based on sources
        if not documents and not web_results:
            # No sources at all
            context = "Không tìm thấy thông tin liên quan trong tài liệu hoặc trên web."

        # Generate response
        answer = await self.llm.generate_response(
            question=question,
            context=context,
            chat_history=chat_history
        )

        logger.info(f"Generated answer using {len(sources)} doc sources + {len(web_sources)} web sources")

        return {
            "answer": answer,
            "sources": sources,
            "web_sources": web_sources,
            "used_web_search": used_web_search,
            "steps": ["generate"]
        }
