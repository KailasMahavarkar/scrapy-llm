"""Response models for API endpoints."""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class JobSubmitResponse(BaseModel):
    """Response when submitting a job."""
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    """Response for job status."""
    job_id: str
    status: str
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    elapsed_seconds: Optional[float] = None
    # URLs or topics depending on job type
    urls: Optional[List[str]] = None
    topics: Optional[List[str]] = None
    # Fields for scrape jobs
    scraped_data_base62: Optional[List[str]] = None  # List of base62 strings (one per result)
    num_sources: Optional[int] = None
    # Fields for synthesize jobs
    synthesized_content: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    sources_count: Optional[int] = None
    error: Optional[str] = None
