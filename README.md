# Scraper Service

A robust, asynchronous web scraping and data synthesis service built with FastAPI, Celery, Redis, and PostgreSQL.

## Features

- **Async Architecture**: Heavy scraping and synthesis tasks run in the background via Celery.
- **Multi-Source Scraping**: 
  - **Playwright**: Full browser automation for complex, JS-heavy sites.
  - **Jina**: Fast, API-based scraping for static content.
- **Smart Search**: Integrated DuckDuckGo search to find relevant content for topics.
- **LLM Synthesis**: Synthesizes scraped data into comprehensive reports using Claude Sonnet (via OpenRouter).
- **Resilient Storage**: Persists jobs and results in PostgreSQL.
- **Stealth**: Rotates user agents to avoid detection.
- **Base62 Encoding**: Safely encodes scraped content to handle special characters and save bandwidth.

## Prerequisites

- **Python 3.10+**
- **PostgreSQL** (for job storage)
- **Redis** (for task queue)

## Quick Start

### 1. Installation

```bash
# Clone repository
git clone <repository-url>
cd scraper

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### 2. Configuration

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```ini
# Scraper Mode: playwright or jina
SCRAPER_MODE=playwright

# Database (PostgreSQL)
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DB_NAME?sslmode=require&channel_binding=require

# Redis Configuration for Celery
CELERY_BROKER_URL=redis://USER:PASSWORD@HOST:PORT
CELERY_RESULT_BACKEND=redis://USER:PASSWORD@HOST:PORT

# Parallel execution
SCRAPER_MAX_PARALLEL=4

# Timeouts
SCRAPER_TIMEOUT=30
SCRAPER_MAX_RETRIES=3

# User Agent
SCRAPER_USER_AGENT=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36

# Server Configuration
HOST=0.0.0.0
PORT=4000

# OpenRouter API Key
OPENROUTER_API_KEY=your_api_key_here
```

### 3. Database Setup

Ensure your PostgreSQL server is running and create the database:

```bash
createdb scraper_db
```

### 4. Run Services

You need to run both the API server and the Celery worker.

**Terminal 1: API Server**
```bash
make server
# Runs on http://localhost:2000
```

**Terminal 2: Celery Worker**
```bash
make worker
# Processes background jobs
```

## API Usage

See [API.md](API.md) for full documentation.

### 1. Scrape by Topic (Search + Scrape)

```bash
curl -X POST http://localhost:2000/api/jobs/topics \
  -H "Content-Type: application/json" \
  -d '{
    "topics": ["binary search algorithm"],
    "max_results": 10,
    "mode": "playwright",
    "synthesize": true
  }'
```

### 2. Scrape Specific URLs

```bash
curl -X POST http://localhost:2000/api/jobs/urls \
  -H "Content-Type: application/json" \
  -d '{
    "urls": ["https://example.com/article"],
    "mode": "jina",
    "synthesize": false
  }'
```

### 3. Check Status

```bash
curl http://localhost:2000/api/jobs/{job_id}
```

## Architecture

The system follows a clean separation of concerns:

- **`src/api`**: FastAPI routes for job submission and status checking.
- **`src/workers`**: Celery tasks that handle the actual work (searching, scraping, synthesizing).
- **`src/core`**: Core logic for scraping (`PlaywrightScraper`, `JinaScraper`) and LLM synthesis (`DataSynthesizer`).
- **`src/services`**: External services like `SearchEngine` (DuckDuckGo) and `UserAgentManager`.
- **`src/models`**: Database models (SQLAlchemy) and Pydantic schemas.
- **`src/config`**: Centralized configuration management.

### Data Flow

1.  **Submission**: User submits a job via API.
2.  **Queue**: Job is pushed to Redis via Celery.
3.  **Processing**: Worker picks up the job:
    *   **Search**: Finds relevant URLs using DuckDuckGo.
    *   **Scrape**: Fetches content using selected mode (Playwright/Jina).
    *   **Synthesize** (Optional): Combines content using LLM.
4.  **Storage**: Results are stored in PostgreSQL.
5.  **Retrieval**: User polls API for results.

## Development

### Project Structure

```
scraper/
├── src/
│   ├── api/        # API Routes
│   ├── config/     # Settings
│   ├── core/       # Scraper & LLM Logic
│   ├── models/     # DB & API Models
│   ├── services/   # Search & User Agents
│   ├── utils/      # Helpers
│   └── workers/    # Celery Tasks
├── main.py         # Entry point
├── Makefile        # Shortcuts
└── requirements.txt
```

### Useful Commands

- **`make server`**: Start API server
- **`make worker`**: Start Celery worker
- **`make clean`**: Remove temporary files
- **`make reset-db`**: Drop and recreate database tables (WARNING: Data loss)

## License

MIT
