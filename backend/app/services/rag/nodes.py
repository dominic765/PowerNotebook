"""
Graph Nodes
Node functions for the Corrective RAG (CRAG) LangGraph workflow
"""

from typing import Dict, List
import re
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

        # Build context from documents and enhanced citations
        context_parts = []
        citations = []  # Enhanced citations with full metadata
        citation_id = 1

        logger.info(f"Building citations from {len(documents)} documents")

        if documents:
            context_parts.append("=== Thông tin từ tài liệu của bạn ===")
            for doc in documents:
                context_parts.append(doc.get("text", ""))

                # Create enhanced citation
                file_type = doc.get("file_type", "txt")
                logger.info(f"Creating citation {citation_id} - file_type: {file_type}, filename: {doc.get('filename')}")
                citation = {
                    "citation_id": citation_id,
                    "document_id": doc.get("document_id", ""),
                    "filename": doc.get("filename", ""),
                    "file_type": file_type,
                    "raw_text": doc.get("text", ""),
                    "chunk_index": doc.get("chunk_index", 0),
                    "relevance_score": doc.get("score", 0),
                    "source_type": "document"
                }

                # Add file-type-specific citation metadata
                if file_type == "pdf":
                    citation.update({
                        "page_number": doc.get("page_number"),
                        "paragraph_start": doc.get("paragraph_start"),
                        "paragraph_end": doc.get("paragraph_end"),
                        "char_start": doc.get("char_start"),
                        "char_end": doc.get("char_end")
                    })
                    # Format citation text
                    page = doc.get("page_number", "?")
                    citation["citation_text"] = f"[{citation_id}] {doc.get('filename', '')}, page {page}"

                elif file_type == "docx":
                    citation.update({
                        "heading": doc.get("heading"),
                        "heading_level": doc.get("heading_level"),
                        "section_path": doc.get("section_path"),
                        "is_table": doc.get("is_table", False),
                        "table_name": doc.get("table_name"),
                        "paragraph_start": doc.get("paragraph_start"),
                        "paragraph_end": doc.get("paragraph_end"),
                        "char_start": doc.get("char_start"),
                        "char_end": doc.get("char_end")
                    })
                    # Format citation text
                    heading = doc.get("heading", "(No Heading)")
                    if doc.get("is_table"):
                        table_name = doc.get("table_name", "Table")
                        citation["citation_text"] = f"[{citation_id}] {doc.get('filename', '')}, {table_name}"
                    else:
                        citation["citation_text"] = f"[{citation_id}] {doc.get('filename', '')}, '{heading}'"

                elif file_type == "txt":
                    citation.update({
                        "line_start": doc.get("line_start"),
                        "line_end": doc.get("line_end"),
                        "paragraph_start": doc.get("paragraph_start"),
                        "paragraph_end": doc.get("paragraph_end")
                    })
                    # Format citation text
                    line_start = doc.get("line_start", "?")
                    line_end = doc.get("line_end", "?")
                    citation["citation_text"] = f"[{citation_id}] {doc.get('filename', '')}, lines {line_start}-{line_end}"

                # Log citation metadata for debugging
                logger.info(f"Citation {citation_id} metadata: page={citation.get('page_number')}, heading={citation.get('heading')}, lines={citation.get('line_start')}-{citation.get('line_end')}")

                citations.append(citation)
                citation_id += 1

        logger.info(f"Total citations created: {len(citations)}")

        # Build citation catalog for LLM enforcement
        citation_catalog = ""
        if citations:
            def _format_location(c: Dict) -> str:
                ftype = c.get("file_type")
                if ftype == "pdf":
                    return f"page {c.get('page_number', '?')}"
                if ftype == "docx":
                    if c.get("is_table"):
                        return c.get("table_name", "table")
                    return c.get("heading", "heading")
                if ftype == "txt":
                    return f"lines {c.get('line_start', '?')}-{c.get('line_end', '?')}"
                return ""

            catalog_lines = []
            for c in citations:
                preview = c.get("raw_text", "").replace("\n", " ")[:200]
                catalog_lines.append(
                    f"- [cid:{c['citation_id']}] {c.get('filename', '')} | {c.get('file_type', '?')} | "
                    f"{_format_location(c)} | chunk {c.get('chunk_index', '?')} | score {(c.get('relevance_score') or 0):.2f} | {preview}"
                )
            citation_catalog = "\n".join(catalog_lines)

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

        # Log first citation for debugging
        logger.info(f"Check final context feed to LLM: {context}")

        # Generate response with strict inline-citation rules
        answer = await self.llm.generate_response(
            question=question,
            context=context,
            chat_history=chat_history,
            citation_catalog=citation_catalog
        )

        # Keep only citations actually referenced by the model (if any)
        used_citation_ids = set(int(match) for match in re.findall(r"\[cid:(\d+)\]", answer))
        if used_citation_ids:
            logger.info(f"Answer referenced citations: {sorted(used_citation_ids)}")
            citations = [c for c in citations if c["citation_id"] in used_citation_ids]
        else:
            logger.warning("No inline citations detected in answer. Returning full citation list for UI.")

        # Backward compatible sources aligned with (possibly filtered) citations
        sources = [{
            "document_id": c["document_id"],
            "filename": c["filename"],
            "chunk_index": c["chunk_index"],
            "text_preview": c["raw_text"][:200],
            "relevance_score": c["relevance_score"],
            "source_type": "document"
        } for c in citations]

        logger.info(f"Generated answer using {len(citations)} cited docs + {len(web_sources)} web sources")

        return {
            "answer": answer,
            "sources": sources,  # Backward compatible format
            "citations": citations,  # Enhanced citations with metadata
            "web_sources": web_sources,
            "used_web_search": used_web_search,
            "steps": ["generate"]
        }
