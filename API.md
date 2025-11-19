# Scraper Service API v2.0

Base URL: `http://localhost:2000`

## Overview

This service provides an asynchronous API for web scraping and data synthesis using Celery workers and PostgreSQL.

All heavy operations (scraping, LLM synthesis) are handled as background jobs.

## Endpoints

### 1. Submit Scrape Job (URLs)

**POST** `/api/jobs/urls`

Create a job to scrape from a specific list of URLs.

**Request:**

```json
{
  "urls": [
    "https://example.com/article1",
    "https://example.com/article2"
  ],
  "mode": "jina",
  "synthesize": false,
  "callback_url": "https://your-server.com/webhook"
}
```

**Fields:**
- `urls` (List[str], required): List of URLs to scrape.
- `mode` (str, optional): Scraper mode: "playwright" or "jina". Default: "jina".
- `user_agent_id` (int, optional): ID of user agent to use.
- `synthesize` (bool, optional): If `true`, synthesize scraped data with LLM. Default: `false`.
- `callback_url` (str, optional): URL to receive a POST request when job completes.

**Response:**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Job submitted successfully",
  "num_urls": 2,
  "synthesize": false
}
```

---

### 2. Submit Scrape Job (Topics)

**POST** `/api/jobs/topics`

Create a job to search for topics, collect URLs, and scrape them.

**Request:**

```json
{
  "topics": [
    "binary search algorithm",
    "time complexity of binary search"
  ],
  "max_results": 10,
  "mode": "playwright",
  "synthesize": true
}
```

**Fields:**
- `topics` (List[str], required): List of topics/queries to search.
- `max_results` (int, optional): Maximum total results to scrape (across all topics). Default: 10.
- `mode` (str, optional): Scraper mode: "playwright" or "jina". Default: "jina".
- `user_agent_id` (int, optional): ID of user agent to use.
- `synthesize` (bool, optional): If `true`, synthesize scraped data with LLM. Default: `false`.
- `callback_url` (str, optional): URL to receive a POST request when job completes.

**Response:**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Job submitted successfully",
  "topics": ["binary search algorithm"],
  "max_results_per_topic": 10,
  "synthesize": true
}
```

---

### 3. Get Job Status

**GET** `/api/jobs/{job_id}`

Get the status and results of a job.

**Response (Completed):**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "topics": ["binary search algorithm"],
  "status": "completed",
  "created_at": "2023-10-27T10:00:00+00:00",
  "started_at": "2023-10-27T10:00:05+00:00",
  "completed_at": "2023-10-27T10:02:30+00:00",
  "elapsed_seconds": 150.5,
  "scraped_data_base62": [
    "2aF8xK9mL3pQ...", 
    "9zXyW5vU3tS..."
  ],
  "num_sources": 5,
  "synthesized_content": "# Binary Search\n\nBinary search is...",
  "metadata": {
    "provider": "anthropic",
    "model": "claude-3-sonnet",
    "sources_count": 5
  }
}
```

**Status Values:**
- `pending`: Job created but not started.
- `scraping`: Currently searching/scraping URLs.
- `synthesizing`: Scraping done, LLM synthesis in progress (only if `synthesize=true`).
- `completed`: Job finished successfully.
- `failed`: Job failed (check `error` field).

---

### 4. List Jobs

**GET** `/api/jobs`

List recent jobs.

**Query Parameters:**
- `limit` (int, optional): Max jobs to return. Default: 100.
- `status` (str, optional): Filter by status (e.g., `completed`, `failed`).

**Response:**

```json
{
  "jobs": [
    {
      "job_id": "...",
      "status": "completed",
      "created_at": "..."
    }
  ],
  "count": 1,
  "limit": 100
}
```

---

### 5. System Endpoints

- **GET** `/`: Service information.
- **GET** `/health`: Health check.

## Data Handling

### Scraped Data (Base62)

To save bandwidth and handle encoding issues, scraped content is returned as a list of base62-encoded strings in `scraped_data_base62`.

**Decoding Example (Python):**

```python
from src.utils.base62 import decode_each_result

encoded_data = ["..."] 
decoded_results = decode_each_result(encoded_data)
# Result: [{"url": "...", "title": "...", "content": "..."}]
```

## Setup Requirements

1.  **PostgreSQL**: Required for storing job results.
    *   Set `DATABASE_URL` in `.env`.
2.  **Redis**: Required message broker for Celery.
    *   Set `CELERY_BROKER_URL` in `.env`.
3.  **Celery Worker**:
    *   Run: `make worker`
4.  **API Server**:
    *   Run: `make server`
