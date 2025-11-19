"""
Core scraping and synthesis logic.
"""

from src.core.base import BaseScraper, ScrapeResult
from src.core.scraper import WebScraper
from src.core.jina_scraper import JinaScraper
from src.core.playwright_scraper import PlaywrightScraper
from src.core.llm_base import LLMService
from src.core.synthesizer import DataSynthesizer

__all__ = [
    "BaseScraper",
    "ScrapeResult",
    "WebScraper",
    "JinaScraper",
    "PlaywrightScraper",
    "LLMService",
    "DataSynthesizer",
]

