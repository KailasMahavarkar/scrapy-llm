"""
Base scraper classes and data structures.
"""
from typing import Optional, List
from abc import ABC, abstractmethod
from dataclasses import dataclass
import logging
import re
import html2text
from src.config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class ScrapeResult:
    """Result from scraping a URL."""
    url: str
    title: str
    content: Optional[str]
    success: bool
    error: Optional[str] = None
    elapsed_time: float = 0.0


class BaseScraper(ABC):
    """Base class for all scrapers."""
    
    def __init__(self, user_agent: Optional[str] = None):
        """
        Initialize base scraper.
        
        Args:
            user_agent: Optional custom user agent string
        """
        self.timeout = settings.scraper_timeout
        self.max_retries = settings.scraper_max_retries
        self.user_agent = user_agent or settings.scraper_user_agent
        self.html_to_text = html2text.HTML2Text()
        self.html_to_text.ignore_links = False
        self.html_to_text.ignore_images = True
        self.html_to_text.body_width = 0
    
    @abstractmethod
    async def scrape_url(self, url: str) -> ScrapeResult:
        """Scrape a single URL."""
        pass
    
    async def scrape_urls_parallel(
        self,
        urls: List[str],
        max_parallel: int = None
    ) -> List[ScrapeResult]:
        """
        Scrape multiple URLs in parallel batches.
        
        Args:
            urls: List of URLs to scrape
            max_parallel: Max parallel instances (defaults to config)
        
        Returns:
            List of ScrapeResults
        """
        import asyncio
        
        max_parallel = max_parallel or settings.scraper_max_parallel
        results = []
        
        # Process in batches
        for i in range(0, len(urls), max_parallel):
            batch = urls[i:i + max_parallel]
            logger.info(f"Scraping batch {i//max_parallel + 1}: {len(batch)} URLs")
            
            # Scrape batch concurrently
            batch_tasks = [self.scrape_url(url) for url in batch]
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # Handle exceptions
            for url, result in zip(batch, batch_results):
                if isinstance(result, Exception):
                    logger.error(f"Error scraping {url}: {result}")
                    results.append(ScrapeResult(
                        url=url,
                        title="",
                        content=None,
                        success=False,
                        error=str(result)
                    ))
                else:
                    results.append(result)
        
        return results
    
    def _clean_text(self, text: str, max_length: int = 4000) -> str:
        """Clean and truncate extracted text."""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        # Remove very long lines (likely not content)
        lines = text.split('\n')
        cleaned_lines = [line for line in lines if len(line) < 500]
        
        cleaned = '\n'.join(cleaned_lines).strip()
        
        # Truncate if too long
        if len(cleaned) > max_length:
            cleaned = cleaned[:max_length] + "..."
        
        return cleaned

