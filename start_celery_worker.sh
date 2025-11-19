#!/bin/bash
# Start Celery worker for scraper service

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Celery will load .env via config.py automatically
# nohup celery -A src.workers.celery_app worker --loglevel=info --concurrency=2 > celery_worker.log 2>&1 &

celery -A src.workers.celery_app worker --loglevel=info --concurrency=1 --pool=prefork -n worker1@%h
