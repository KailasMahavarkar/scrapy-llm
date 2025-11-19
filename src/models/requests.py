"""Request models for API endpoints."""
from pydantic import BaseModel, Field
from typing import List, Optional


class ScrapeUrlsRequest(BaseModel):
    """Request to scrape from a list of URLs."""
    urls: List[str] = Field(..., description="List of URLs to scrape")
    mode: Optional[str] = Field(None, description="Scraper mode: playwright or jina")
    user_agent_id: Optional[int] = Field(None, description="User agent ID")
    synthesize: bool = Field(False, description="If True, synthesize scraped data with LLM")
    callback_url: Optional[str] = Field(None, description="Optional callback URL")


class ScrapeTopicsRequest(BaseModel):
    """Request to search topics and scrape results."""
    topics: List[str] = Field(..., description="List of topics/queries to search")
    max_results: int = Field(10, description="Maximum results per topic (default: 10)")
    mode: Optional[str] = Field(None, description="Scraper mode: playwright or jina")
    user_agent_id: Optional[int] = Field(None, description="User agent ID")
    synthesize: bool = Field(False, description="If True, synthesize scraped data with LLM")
    callback_url: Optional[str] = Field(None, description="Optional callback URL")
