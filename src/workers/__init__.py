"""
Background workers - Celery app and task definitions.
"""

from src.workers.celery_app import celery_app
from src.workers.tasks import scrape_urls_task, scrape_topics_task

__all__ = [
    "celery_app",
    "scrape_urls_task",
    "scrape_topics_task",
]

