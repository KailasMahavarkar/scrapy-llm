"""
Data models - Database models, request/response schemas.
"""

from src.models.database import (
    Database,
    Job,
    JobStatus,
    get_database,
    init_database,
    close_database,
)
from src.models.requests import ScrapeUrlsRequest, ScrapeTopicsRequest
from src.models.responses import *

__all__ = [
    # Database
    "Database",
    "Job",
    "JobStatus",
    "get_database",
    "init_database",
    "close_database",
    # Requests
    "ScrapeUrlsRequest",
    "ScrapeTopicsRequest",
]

