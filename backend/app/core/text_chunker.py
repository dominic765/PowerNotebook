"""
Text Chunker
Split text into chunks for embedding and retrieval
"""

from typing import List, Dict, Optional
import re
from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class TextChunker:
    """
    Intelligent text chunking with overlap
    
    Uses recursive character splitting strategy:
    1. Try to split by paragraphs
    2. If too large, split by sentences
    3. If still too large, split by words
    """
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        separators: List[str] = None
    ):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]
        
    def chunk_text(self, text: str) -> List[Dict]:
        """
        Split text into chunks with metadata
        
        Args:
            text: Input text to chunk
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        # Clean text first
        text = self._clean_text(text)
        
        if not text:
            return []
        
        # Split using recursive strategy
        chunks = self._recursive_split(text)
        
        # Add metadata to chunks
        result = []
        for i, chunk in enumerate(chunks):
            if chunk.strip():
                result.append({
                    "text": chunk.strip(),
                    "chunk_index": i,
                    "char_count": len(chunk),
                    "word_count": len(chunk.split())
                })
        
        logger.info(f"Created {len(result)} chunks from {len(text)} characters")
        return result
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        # Strip leading/trailing whitespace
        text = text.strip()
        return text
    
    def _recursive_split(
        self, 
        text: str, 
        separators: List[str] = None
    ) -> List[str]:
        """Recursively split text using different separators"""
        if separators is None:
            separators = self.separators.copy()
        
        # Base case: text is small enough
        if len(text) <= self.chunk_size:
            return [text] if text.strip() else []
        
        # No more separators to try
        if not separators:
            return self._split_by_size(text)
        
        separator = separators[0]
        remaining_separators = separators[1:]
        
        # Split by current separator
        if separator:
            splits = text.split(separator)
        else:
            # Empty separator means split by character
            return self._split_by_size(text)
        
        # Merge splits into chunks
        chunks = []
        current_chunk = []
        current_length = 0
        
        for split in splits:
            split_length = len(split)
            
            # If single split is too large, recursively split it
            if split_length > self.chunk_size:
                # First, add current chunk if any
                if current_chunk:
                    chunks.append(separator.join(current_chunk))
                    current_chunk = []
                    current_length = 0
                
                # Recursively split the large piece
                sub_chunks = self._recursive_split(split, remaining_separators)
                chunks.extend(sub_chunks)
                continue
            
            # Check if adding this split would exceed chunk size
            new_length = current_length + split_length + len(separator)
            
            if new_length > self.chunk_size and current_chunk:
                # Save current chunk and start new one
                chunks.append(separator.join(current_chunk))
                
                # Keep overlap from end of current chunk
                overlap_text = self._get_overlap_text(current_chunk, separator)
                
                if overlap_text:
                    current_chunk = [overlap_text, split]
                    current_length = len(overlap_text) + split_length + len(separator)
                else:
                    current_chunk = [split]
                    current_length = split_length
            else:
                current_chunk.append(split)
                current_length = new_length
        
        # Don't forget the last chunk
        if current_chunk:
            chunks.append(separator.join(current_chunk))
        
        return chunks
    
    def _split_by_size(self, text: str) -> List[str]:
        """Split text by fixed size as last resort"""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Try to find a good break point
            if end < len(text):
                # Look for space near the end
                space_pos = text.rfind(" ", start, end)
                if space_pos > start:
                    end = space_pos + 1
            
            chunks.append(text[start:end])
            start = end - self.chunk_overlap
        
        return chunks
    
    def _get_overlap_text(
        self, 
        chunk_parts: List[str], 
        separator: str
    ) -> Optional[str]:
        """Get overlap text from end of chunk"""
        if not chunk_parts:
            return None
        
        full_text = separator.join(chunk_parts)
        
        if len(full_text) <= self.chunk_overlap:
            return full_text
        
        # Get last N characters
        overlap = full_text[-self.chunk_overlap:]
        
        # Try to start at a word boundary
        space_pos = overlap.find(" ")
        if space_pos > 0:
            overlap = overlap[space_pos + 1:]
        
        return overlap if overlap.strip() else None
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation)"""
        # Average ~4 characters per token for English
        # Vietnamese might be different
        return len(text) // 4
