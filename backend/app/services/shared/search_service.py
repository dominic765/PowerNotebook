"""
Search Service
Web search fallback when local content is insufficient
"""

from typing import List, Dict, Optional
import httpx

from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class SearchService:
    """Web search service for fallback searches"""

    def __init__(self):
        self.serpapi_key = settings.SERPAPI_API_KEY
        self.google_api_key = settings.GOOGLE_API_KEY
        self.google_cse_id = settings.GOOGLE_CSE_ID

    async def search(
        self,
        query: str,
        num_results: int = 5
    ) -> List[Dict]:
        """
        Search the web for information

        Args:
            query: Search query
            num_results: Number of results to return

        Returns:
            List of search results
        """
        # Try SerpAPI first
        if self.serpapi_key:
            return await self._search_serpapi(query, num_results)

        # Fallback to Google Custom Search
        if self.google_api_key and self.google_cse_id:
            return await self._search_google(query, num_results)

        logger.warning("No search API configured")
        return []

    async def _search_serpapi(
        self,
        query: str,
        num_results: int
    ) -> List[Dict]:
        """Search using SerpAPI"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://serpapi.com/search",
                    params={
                        "q": query,
                        "api_key": self.serpapi_key,
                        "num": num_results
                    }
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("organic_results", [])[:num_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": item.get("snippet", "")
                    })

                return results

        except Exception as e:
            logger.error(f"SerpAPI search failed: {e}")
            return []

    async def _search_google(
        self,
        query: str,
        num_results: int
    ) -> List[Dict]:
        """Search using Google Custom Search API"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params={
                        "q": query,
                        "key": self.google_api_key,
                        "cx": self.google_cse_id,
                        "num": num_results
                    }
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("items", []):
                    results.append({
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": item.get("snippet", "")
                    })

                return results

        except Exception as e:
            logger.error(f"Google search failed: {e}")
            return []

    def format_results_as_context(self, results: List[Dict]) -> str:
        """Format search results as context for LLM"""
        if not results:
            return ""

        context_parts = ["Thông tin tìm kiếm từ web:\n"]

        for i, result in enumerate(results, 1):
            context_parts.append(f"""
{i}. {result.get('title', '')}
   URL: {result.get('url', '')}
   {result.get('snippet', '')}
""")

        return "\n".join(context_parts)


# Singleton instance
_search_service = None

def get_search_service() -> SearchService:
    """Get singleton SearchService instance"""
    global _search_service
    if _search_service is None:
        _search_service = SearchService()
    return _search_service
