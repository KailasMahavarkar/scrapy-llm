"""
Jina.ai-based scraper implementation (API-based, no browser needed).
"""
import asyncio
from typing import Optional
from datetime import datetime
import logging
import requests
from src.core.base import BaseScraper, ScrapeResult

logger = logging.getLogger(__name__)

class JinaScraper(BaseScraper):
    """Scraper using Jina.ai Reader API (free, no browser needed)."""
    
    JINA_API_URL = "https://r.jina.ai/"
    
    def __init__(self, user_agent: Optional[str] = None):
        """
        Initialize Jina scraper.
        
        Args:
            user_agent: Optional custom user agent string (not used by Jina API)
        """
        super().__init__(user_agent=user_agent)
    
    async def scrape_url(self, url: str) -> ScrapeResult:
        """Scrape URL using Jina.ai."""
        start_time = datetime.now()
        
        try:
            # Jina.ai Reader: prefix URL with r.jina.ai/
            jina_url = f"{self.JINA_API_URL}{url}"
            
            headers = {
                'User-Agent': self.user_agent
            }
            
            # Make request in executor to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(jina_url, headers=headers, timeout=self.timeout)
            )
            
            response.raise_for_status()
            
            # Jina returns clean markdown text
            content = response.text
            
            # Extract title from first line
            lines = content.split('\n')
            title = lines[0].strip('# ') if lines else url
            
            cleaned_content = self._clean_text(content)
            elapsed = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Scraped {url} via Jina in {elapsed:.2f}s ({len(cleaned_content)} chars)")
            
            return ScrapeResult(
                url=url,
                title=title,
                content=cleaned_content,
                success=True,
                elapsed_time=elapsed
            )
        
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            logger.error(f"Jina scraping failed for {url}: {e}")
            
            return ScrapeResult(
                url=url,
                title="",
                content=None,
                success=False,
                error=str(e),
                elapsed_time=elapsed
            )

