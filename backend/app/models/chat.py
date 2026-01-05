"""
Chat Models
Pydantic schemas for chat operations
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class ChatMessage(BaseModel):
    """Schema for a chat message"""
    role: str  # user, assistant
    content: str


class ChatRequest(BaseModel):
    """Schema for chat request"""
    message: str = Field(..., min_length=1)
    notebook_id: str
    chat_history: Optional[List[ChatMessage]] = None
    enable_web_search: bool = False  # NEW: Force enable web search


class SourceReference(BaseModel):
    """Schema for source reference in answer"""
    document_id: str
    filename: str
    chunk_index: int
    text_preview: str
    relevance_score: float
    source_type: str = "document"  # "document" or "web"


class WebSourceReference(BaseModel):
    """Schema for web search source"""
    title: str
    url: str
    content: str
    score: float = 0.0


class ChatResponse(BaseModel):
    """Schema for chat response"""
    message: str
    sources: List[SourceReference] = []
    web_sources: List[WebSourceReference] = []  # NEW: Web search sources
    metadata: Dict[str, Any] = {}
    chat_history: Optional[List[ChatMessage]] = []  # Return updated chat history to maintain conversation
