"""
Main web scraper class that coordinates different scraping strategies.
"""
import asyncio
from typing import List, Dict, Optional, Any
import logging

from src.core.base import ScrapeResult
from src.core.playwright_scraper import PlaywrightScraper
from src.core.jina_scraper import JinaScraper
from src.services.search import SearchEngine
from src.config.settings import settings

logger = logging.getLogger(__name__)


class WebScraper:
    """
    Main scraper class that coordinates different scraping strategies.
    """

    def __init__(self, mode: str = None, user_agent: Optional[str] = None):
        """
        Initialize scraper with specified mode and user agent.

        Args:
            mode: 'playwright' or 'jina' (defaults to config)
            user_agent: Optional custom user agent string
        """
        self.mode = mode or settings.scraper_mode
        self.user_agent = user_agent
        self.search_engine = SearchEngine()
        logger.info(f"Initializing WebScraper in {self.mode} mode")

        if self.mode == "playwright":
            self.scraper = PlaywrightScraper(user_agent=user_agent)
        elif self.mode == "jina":
            self.scraper = JinaScraper(user_agent=user_agent)
        else:
            logger.warning(f"Unknown scraper mode '{self.mode}', defaulting to jina")
            self.scraper = JinaScraper(user_agent=user_agent)

    async def scrape_url(self, url: str) -> ScrapeResult:
        """Scrape a single URL."""
        return await self.scraper.scrape_url(url)

    async def scrape_urls_parallel(
        self,
        urls: List[str],
        max_parallel: int = None
    ) -> List[ScrapeResult]:
        """Scrape multiple URLs in parallel."""
        return await self.scraper.scrape_urls_parallel(urls, max_parallel)

    async def search_and_scrape(
        self,
        query: str,
        num_results: int = 20
    ) -> List[ScrapeResult]:
        """
        Search Google and scrape top results.

        Args:
            query: Search query
            num_results: Number of results to scrape

        Returns:
            List of ScrapeResults
        """
        logger.info(f"Searching and scraping: {query}")

        # Get search results
        search_results = await self._search_google(query, num_results)

        if not search_results:
            logger.warning("No search results found")
            return []

        # Extract URLs
        urls = [r["url"] for r in search_results[:num_results]]
        logger.info(f"Found {len(urls)} URLs to scrape")

        # Scrape URLs in parallel
        results = await self.scrape_urls_parallel(urls)

        # Filter successful results
        successful = [r for r in results if r.success and r.content]
        logger.info(f"Successfully scraped {len(successful)}/{len(results)} URLs")

        return successful

    async def _search_google(self, query: str, num_results: int) -> List[Dict[str, str]]:
        """Search using DuckDuckGo via SearchEngine."""
        try:
            logger.info(f"Searching DuckDuckGo for: {query} (requesting {num_results} results)")
            
            # Use SearchEngine to get results
            search_results = await self.search_engine.search(query, num_results)
            
            # Format results to match expected format (with 'snippet' key for compatibility)
            results = []
            for result in search_results:
                results.append({
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "snippet": result.get("description", "")
                })

            logger.info(f"Found {len(results)} search results")
            if len(results) == 0:
                logger.warning(f"No results found for query: {query}")

            return results

        except Exception as e:
            logger.error(f"Error searching DuckDuckGo: {e}", exc_info=True)
            # Fallback to empty list if search fails
            return []

    async def gather_problem_context(
        self,
        problem_number: int,
        num_sources: int = 20
    ) -> Dict[str, Any]:
        """
        Gather context for a LeetCode problem.

        Args:
            problem_number: LeetCode problem number
            num_sources: Number of sources to scrape

        Returns:
            Dictionary with problem info and sources
        """
        logger.info(f"Gathering context for LeetCode problem #{problem_number}")

        query = f"leetcode {problem_number} solution explanation"
        results = await self.search_and_scrape(query, num_sources)

        # Format sources
        sources = []
        for result in results:
            sources.append({
                "title": result.title,
                "url": result.url,
                "content": result.content,
                "elapsed_time": result.elapsed_time
            })

        return {
            "problem_info": {
                "title": f"Problem {problem_number}",
                "description": f"LeetCode Problem #{problem_number}",
                "number": problem_number
            },
            "sources": sources
        }

    async def gather_topic_context(
        self,
        topic_name: str,
        num_sources: int = 20
    ) -> Dict[str, Any]:
        """
        Gather context for an algorithm topic.

        Args:
            topic_name: Name of the algorithm/topic (e.g., "binary search", "dynamic programming")
            num_sources: Number of sources to scrape

        Returns:
            Dictionary with topic info and sources
        """
        logger.info(f"Gathering context for algorithm topic: {topic_name}")

        query = f"{topic_name} algorithm explanation tutorial"
        results = await self.search_and_scrape(query, num_sources)

        # Format sources
        sources = []
        for result in results:
            sources.append({
                "title": result.title,
                "url": result.url,
                "content": result.content,
                "elapsed_time": result.elapsed_time
            })

        return {
            "topic_info": {
                "title": topic_name.title(),
                "description": f"Algorithm: {topic_name}",
                "name": topic_name
            },
            "sources": sources
        }

    async def close(self):
        """Close scraper resources."""
        if isinstance(self.scraper, PlaywrightScraper):
            await self.scraper.close()


if __name__ == '__main__':
    scraper = WebScraper(mode="playwright")
    scraper.gather_problem_context(1)
