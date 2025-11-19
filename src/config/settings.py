"""
Scraper Service Configuration
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional, Dict
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables explicitly
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class ScraperSettings(BaseSettings):
    """Scraper service settings."""
    
    model_config = SettingsConfigDict(
        case_sensitive=False,
        extra="ignore"
    )
    
    # Scraper Mode: playwright or jina
    scraper_mode: str = "jina"
    
    # Parallel execution
    scraper_max_parallel: int = 4
    
    # Timeouts
    scraper_timeout: int = 30
    scraper_max_retries: int = 3
    search_timeout: float = 10.0
    playwright_wait_timeout: int = 10000  # ms
    
    # Limits
    max_search_candidates: int = 50  # Cap for search candidates before scraping
    
    # User Agent
    scraper_user_agent: str = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    # Synthesis Configuration
    max_source_chars: int = Field(
        default=5000,
        description="Maximum characters per source to include in synthesis context"
    )
    
    # OpenRouter / LLM Configuration
    openrouter_api_key: Optional[str] = None
    frontend_url: str = "http://localhost:4000"
    default_temperature: float = 0.7
    max_tokens: int = 4000
    
    # LLM Providers (mapping provider keys to OpenRouter model names)
    llm_providers: Dict[str, str] = Field(
        default={
            "google": "google/gemini-2.5-pro",
            "anthropic": "anthropic/claude-sonnet-4.5",
            "openai": "openai/gpt-5",
        }
    )
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 2000
    
    # Database Configuration (PostgreSQL)
    database_url: str = Field(
        default="postgresql://user:password@localhost:5432/scraper_db",
        description="PostgreSQL database URL (set DATABASE_URL env var)"
    )

    # Celery Configuration
    celery_broker_url: Optional[str] = Field(
        default="redis://localhost:6379/0",
        description="Redis broker URL for Celery (set CELERY_BROKER_URL env var)"
    )
    celery_result_backend: Optional[str] = Field(
        default=None,
        description="Redis result backend URL for Celery (set CELERY_RESULT_BACKEND env var, defaults to broker URL)"
    )
    
    def __init__(self, **kwargs):
        """Initialize settings with default result backend if not provided."""
        super().__init__(**kwargs)
        # If result backend not set, use broker URL
        if self.celery_result_backend is None:
            self.celery_result_backend = self.celery_broker_url


# Global settings instance
settings = ScraperSettings()


