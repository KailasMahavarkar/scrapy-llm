from typing import List, Dict
import asyncio
import httpx
from urllib.parse import urlparse, parse_qs, unquote
from src.services.user_agent import user_agent_manager


from src.config.settings import settings

class SearchEngine:
    async def search(self, query: str, num_results: int = 20) -> List[Dict[str, str]]:
        """
        Search using DuckDuckGo.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            List of search results with title, url, and description: [{"title": "...", "url": "...", "description": "..."}]
        """
        return await self._search_duckduckgo(query, num_results)

    async def _search_duckduckgo(self, query: str, num_results: int) -> List[Dict[str, str]]:
        """Search using DuckDuckGo HTML (no API needed, less aggressive)."""
        async with httpx.AsyncClient() as client:
            url = "https://html.duckduckgo.com/html/"
            params = {"q": query}
            headers = {
                "User-Agent": user_agent_manager.get_random_desktop() or "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            }
            response = await client.get(url, params=params, headers=headers, timeout=settings.search_timeout)
            response.raise_for_status()

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')

            results = []
            for result in soup.find_all('div', class_='result')[:num_results]:
                try:
                    title_elem = result.find('a', class_='result__a')
                    if not title_elem:
                        continue

                    title = title_elem.get_text(strip=True)
                    href = title_elem.get('href', '')
                    url = self._extract_ddg_url(href)

                    if not title or not url:
                        continue

                    # Extract description/snippet
                    desc_elem = result.find('div', class_='result__snippet') or result.find('a', class_='result__snippet')
                    description = desc_elem.get_text(strip=True) if desc_elem else ""

                    results.append({
                        "title": title,
                        "url": url,
                        "description": description
                    })
                except Exception:
                    continue

            return results

    def _extract_ddg_url(self, href: str) -> str:
        """Extract actual URL from DuckDuckGo redirect URL."""
        if not href:
            return ""

        # Handle protocol-relative URLs
        if href.startswith('//'):
            href = 'https:' + href

        try:
            parsed = urlparse(href)

            # Check if it's a DuckDuckGo redirect URL
            if 'duckduckgo.com' in parsed.netloc and '/l/' in parsed.path:
                # Extract the uddg parameter
                query_params = parse_qs(parsed.query)
                if 'uddg' in query_params:
                    # URL decode the actual URL
                    actual_url = unquote(query_params['uddg'][0])
                    return actual_url

            # If not a redirect, return as-is (but ensure it has protocol)
            if parsed.scheme:
                return href
            elif href.startswith('//'):
                return 'https:' + href
            else:
                return 'https://' + href

        except Exception:
            # If parsing fails, return original
            return href if href.startswith('http') else ''


if __name__ == "__main__":
    import asyncio
    search = SearchEngine()
    results = asyncio.run(search.search(
        query="how to make a website",
    ))
    print(len(results))
