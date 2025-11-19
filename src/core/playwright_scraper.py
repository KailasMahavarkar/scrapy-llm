"""
Playwright-based scraper implementation.
"""
from typing import Optional
from datetime import datetime
import logging
import re

from playwright.async_api import async_playwright, Browser, Page
from bs4 import BeautifulSoup
from src.core.base import BaseScraper, ScrapeResult

from src.config.settings import settings

logger = logging.getLogger(__name__)


class PlaywrightScraper(BaseScraper):
    """Scraper using Playwright (more modern, async-native)."""

    def __init__(self, user_agent: Optional[str] = None):
        """
        Initialize Playwright scraper.

        Args:
            user_agent: Optional custom user agent string
        """
        super().__init__(user_agent=user_agent)
        self._browser: Optional[Browser] = None
        self._playwright = None

    async def _get_browser(self) -> Browser:
        """Get or create browser instance."""
        if not self._browser:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled'
                ]
            )
        return self._browser

    async def scrape_url(self, url: str) -> ScrapeResult:
        """Scrape URL using Playwright."""
        start_time = datetime.now()
        page: Optional[Page] = None

        try:
            browser = await self._get_browser()
            page = await browser.new_page(
                user_agent=self.user_agent
            )

            # Navigate to URL
            await page.goto(url, timeout=self.timeout * 1000, wait_until='domcontentloaded')

            # Wait for content
            await page.wait_for_selector('body', timeout=settings.playwright_wait_timeout)

            # Get title
            title = await page.title()

            # Remove unwanted elements
            await page.evaluate('''
                () => {
                    ['script', 'style', 'nav', 'footer', 'header', 'aside'].forEach(tag => {
                        document.querySelectorAll(tag).forEach(el => el.remove());
                    });
                }
            ''')

            # Get content
            content_html = await page.content()
            soup = BeautifulSoup(content_html, 'lxml')

            # Find main content
            main_content = (
                soup.find('main') or
                soup.find('article') or
                soup.find(class_=re.compile('content|post|article')) or
                soup.find('body')
            )

            if main_content:
                text_content = self.html_to_text.handle(str(main_content))
                cleaned_content = self._clean_text(text_content)
            else:
                cleaned_content = None

            elapsed = (datetime.now() - start_time).total_seconds()

            logger.info(f"Scraped {url} in {elapsed:.2f}s ({len(cleaned_content) if cleaned_content else 0} chars)")

            return ScrapeResult(
                url=url,
                title=title,
                content=cleaned_content,
                success=True,
                elapsed_time=elapsed
            )

        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            logger.error(f"Playwright scraping failed for {url}: {e}")

            return ScrapeResult(
                url=url,
                title="",
                content=None,
                success=False,
                error=str(e),
                elapsed_time=elapsed
            )

        finally:
            if page:
                await page.close()

    async def close(self):
        """Close browser."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
