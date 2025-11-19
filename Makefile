.PHONY: help install dev server worker reset-db test clean

help:
	@echo "Available commands:"
	@echo "  make install     - Install dependencies"
	@echo "  make dev         - Run in development mode"
	@echo "  make server      - Start FastAPI server"
	@echo "  make worker      - Start Celery worker"
	@echo "  make reset-db    - Reset database schema"
	@echo "  make test        - Run tests"
	@echo "  make clean       - Clean up temp files"

install:
	pip install -r requirements.txt
	playwright install

dev: server

server:
	python main.py

worker:
	celery -A src.workers.celery_app worker --loglevel=info --concurrency=1 --pool=prefork -n worker1@%h

reset-db:
	python reset_database.py

test:
	pytest tests/

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
