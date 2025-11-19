# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a standalone FastAPI-based web scraping service that:
- Searches the web (DuckDuckGo) for topics
- Scrapes content from multiple URLs in parallel
- Synthesizes scraped data using LLMs (via OpenRouter)
- Provides async job queue processing using Celery + Redis

The service runs on port 2000 and is designed to gather and synthesize information about algorithm topics and LeetCode problems.

## Architecture

### Core Components

**main.py** - FastAPI application server
- Defines REST API endpoints (see API.md)
- Manages scraper lifecycle and CORS configuration
- Coordinates between job queue, scrapers, and synthesizer

**web_scraper.py** - Main scraper coordinator
- Delegates to either PlaywrightScraper or JinaScraper based on mode
- Integrates with SearchEngine for DuckDuckGo searches
- Provides high-level scraping methods (search_and_scrape, gather_problem_context, etc.)

**Scraper Implementations:**
- **jina_scraper.py** - API-based scraping using Jina Reader (faster, no browser required)
- **playwright_scraper.py** - Browser automation for JavaScript-heavy sites
- **base.py** - Base classes (BaseScraper, ScrapeResult dataclass)

**data_synthesizer.py** - LLM-based content synthesis
- Combines content from multiple sources into comprehensive documents
- Uses detailed prompts optimized for information retention
- Defaults to Claude Sonnet 4.5 via OpenRouter

**llm_base.py** - LLM service abstraction
- Unified interface for calling LLMs via OpenRouter
- Supports multiple providers (Google, Anthropic, OpenAI)
- Handles both streaming and non-streaming responses

**Async Job Queue:**
- **job_queue.py** - JobQueue class wrapping Celery operations
- **celery_app.py** - Celery app configuration
- **celery_tasks.py** - Background task definitions (synthesize_scraped_data_task, scrape_and_synthesize_task)

**Supporting Modules:**
- **config.py** - Pydantic settings loaded from .env
- **search_engine.py** - DuckDuckGo search integration
- **user_agent_manager.py** - User agent rotation management

### Data Flow

1. **Pipeline Request** → `/api/crawler/pipeline`
   - Search DuckDuckGo for topic
   - Extract URLs from results
   - Scrape URLs in parallel (async)
   - Return raw scraped data

2. **Synthesis Request** → `/api/crawler/synthesize`
   - Same as pipeline but submits synthesis job to Celery queue
   - Returns job_id immediately (non-blocking)
   - Worker processes synthesis in background

3. **Job Status** → `/api/jobs/{job_id}`
   - Check Celery task status
   - Retrieve synthesized content when complete

## Development Commands

### Start Services

**1. Start FastAPI server:**
```bash
./start.sh
# or
python main.py
```
Server runs on http://localhost:2000 (or PORT from .env)

**2. Start Celery workers (required for synthesis jobs):**
```bash
./start_celery_worker.sh
# or
celery -A celery_app worker --loglevel=info --concurrency=2
```

**3. Start Redis (required for Celery):**
```bash
# If using local Redis:
redis-server

# Or configure remote Redis in .env (see CELERY_BROKER_URL)
```

### Dependencies

Install all dependencies:
```bash
pip install -r requirements.txt
```

Install Playwright browsers (if using playwright mode):
```bash
playwright install
```

### Configuration

Edit `.env` file:
- `SCRAPER_MODE` - "playwright" or "jina" (default: jina)
- `OPENROUTER_API_KEY` - Required for LLM synthesis
- `CELERY_BROKER_URL` - Redis URL for Celery queue
- `SCRAPER_MAX_PARALLEL` - Max parallel scraping (default: 4)
- `PORT` - Server port (default: 2000)

## Key Implementation Details

### Scraper Modes

**Jina Mode (default):**
- Uses Jina Reader API for fast, API-based scraping
- No browser overhead
- Good for static content

**Playwright Mode:**
- Full browser automation
- Handles JavaScript-rendered content
- Slower but more reliable for complex sites
- Requires `playwright install`

### LLM Provider Configuration

LLM calls go through OpenRouter API. Provider mappings in config.py:
```python
llm_providers = {
    "google": "google/gemini-2.5-pro",
    "anthropic": "anthropic/claude-sonnet-4.5",
    "openai": "openai/gpt-5"
}
```

DataSynthesizer uses `provider_key="anthropic"` by default.

### Celery Task Processing

Tasks run in separate worker processes:
- `synthesize_scraped_data_task` - Synthesize pre-scraped data
- `scrape_and_synthesize_task` - Scrape URLs then synthesize
- Workers must be started separately (see start_celery_worker.sh)
- Task state tracked via AsyncResult in job_queue.py

### Content Synthesis Strategy

The synthesis prompt (SYNTHESIS_SYSTEM_PROMPT in data_synthesizer.py) emphasizes:
- **Maximum information retention** - preserve all unique facts
- **Expansion not summarization** - build comprehensive documents
- Source citations using [Source N] notation
- Organized sections with markdown hierarchy

This differs from typical summarization - the goal is comprehensive synthesis.

## API Reference

See `API.md` for complete endpoint documentation.

Key endpoints:
- `POST /api/crawler/pipeline` - Search + scrape, return raw data
- `POST /api/crawler/synthesize` - Search + scrape + queue synthesis job
- `GET /api/jobs/{job_id}` - Get job status and results
- `POST /api/scrape/url` - Scrape single URL
- `POST /api/scrape/urls` - Scrape multiple URLs in parallel
- `GET /api/user-agents` - List available user agents

## Common Patterns

### Adding a New Scraper Mode

1. Create new scraper class extending `BaseScraper` in base.py
2. Implement `scrape_url()` method
3. Add mode to WebScraper.__init__() in web_scraper.py
4. Update config.py with new mode option

### Modifying Synthesis Prompts

Edit prompts in data_synthesizer.py:
- `SYNTHESIS_SYSTEM_PROMPT` - System-level instructions
- `SYNTHESIS_USER_PROMPT_TEMPLATE` - Template for user prompt

LLM parameters (temperature, max_tokens) set in synthesize_scraped_data() method.

### Adding New LLM Provider

1. Add provider to `llm_providers` dict in config.py
2. Use OpenRouter model identifier format: "provider/model-name"
3. Call via `llm_service.call_llm(provider_key="your_provider", ...)`
