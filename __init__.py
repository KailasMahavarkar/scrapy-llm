"""
Scraper package - Web scraping service with multiple backend implementations.
"""
from .web_scraper import WebScraper
from .base import ScrapeResult

__all__ = ["WebScraper", "ScrapeResult"]

