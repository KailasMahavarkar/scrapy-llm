# Architecture Update: Result Storage

## Key Change: Database-First Storage

We have optimized the scraper architecture to minimize Redis dependency and ensure data persistence.

### 1. Result Storage
- **Where**: PostgreSQL Database (`jobs` table)
- **How**: Tasks directly update the database using `db.update_scrape_result` and `db.update_synthesis_result`.
- **What**: Full scraped content and synthesized text are stored ONLY in the database.

### 2. Task Queue (Celery/Redis)
- **Role**: Orchestration only.
- **Payload**: Minimal task arguments.
- **Result**: Tasks return **only the Job ID** and status to Celery.
- **Config**: Result backend is disabled (`result_backend = None`) and `task_ignore_result = True` to prevent Redis bloat.

### 3. Connection Optimization
- **Singleton Database**: `get_database()` uses a singleton pattern to reuse the PostgreSQL connection across task execution.
- **Redis Limits**: Strict connection pooling (max 1-2 connections per worker) to respect Redis Cloud free tier limits.

## Accessing Results

Do **NOT** use Celery `AsyncResult.get()` to fetch data. Instead, query the API or Database:

**Via API:**
```bash
GET /api/jobs/{job_id}
```

**Via Code:**
```python
from src.models import get_database
db = get_database()
job = db.get_job(job_id)
print(job["scraped_data_base62"])
```

