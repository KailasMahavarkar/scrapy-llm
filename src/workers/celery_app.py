"""
Celery application configuration for task queue.
"""
import re
from celery import Celery
from src.config.settings import settings

# Create Celery app
celery_app = Celery("scraper", include=["src.workers.tasks"])


def extract_redis_url(url_string: str) -> str:
    """Extract Redis URL from string, handling redis-cli command format."""
    if not url_string:
        return url_string
    
    # Extract URL from redis-cli command format if needed: "redis-cli -u redis://..."
    if not url_string.startswith("redis://"):
        match = re.search(r'redis://[^\s]+', url_string)
        if match:
            url_string = match.group(0)
    
    # Clean up trailing slashes and whitespace
    url_string = url_string.strip().rstrip('/')
    
    # Ensure we have a database number (required for Redis Cloud)
    # If URL doesn't end with /N (where N is a number), add /0
    if not re.search(r'/\d+$', url_string):
        url_string += '/0'
    
    return url_string


# Configure Redis as the message broker
broker_url = extract_redis_url(settings.celery_broker_url)
celery_app.conf.broker_url = broker_url

# Disable Redis result backend to save connections
# We store results in PostgreSQL manually in the tasks
celery_app.conf.result_backend = None

# Celery configuration
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution
    task_track_started=True,
    task_time_limit=600,  # 10 minutes hard limit
    task_soft_time_limit=540,  # 9 minutes soft limit
    task_acks_late=True,  # Acknowledge tasks after completion
    task_reject_on_worker_lost=True,
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=50,
    worker_disable_rate_limits=True,
    
    # Broker (Redis) connection settings - Extremely conservative
    broker_connection_retry=True,
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=None, # Retry forever
    broker_pool_limit=1,  # STRICT: 1 connection only
    
    # Redis-specific settings
    broker_transport_options={
        'visibility_timeout': 3600,
        'max_connections': 2,
        'socket_keepalive': True,
        'health_check_interval': 60,
    },
    
    # No result backend settings needed
    task_ignore_result=True, # Don't store results in Redis
)

