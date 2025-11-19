"""
API routes for the scraper service.
Two main endpoints:
1. /api/jobs/urls - Scrape from provided URLs
2. /api/jobs/topics - Search topics, combine URLs, then scrape
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional

from src.models.requests import ScrapeUrlsRequest, ScrapeTopicsRequest
from src.models.database import get_database
from src.workers.tasks import scrape_urls_task, scrape_topics_task
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/api/jobs/urls", response_model=Dict[str, Any])
async def create_urls_job(request: ScrapeUrlsRequest):
    """
    Create a job to scrape from a list of URLs.
    
    - **urls**: List of URLs to scrape
    - **mode**: Scraper mode (playwright or jina, default: jina)
    - **user_agent_id**: Optional user agent ID
    - **synthesize**: If True, synthesize scraped data with LLM (default: False)
    - **callback_url**: Optional callback URL to receive results
    
    Returns:
        Job ID and status
    """
    try:
        db = get_database()
        
        # Submit Celery task (task will use its own ID)
        task = scrape_urls_task.delay(
            urls=request.urls,
            scraper_mode=request.mode,
            user_agent_id=request.user_agent_id,
            synthesize=request.synthesize,
            topic=None  # No specific topic for URL-based scraping
        )
        
        # Create job in database with Celery task ID
        job = db.create_job(
            job_id=task.id,
            topics=[],  # No topics for URL scraping
            urls=request.urls,
            scraper_mode=request.mode,
            user_agent_id=request.user_agent_id,
            callback_url=request.callback_url
        )
        
        logger.info(f"Created URL scrape job: {task.id}")
        
        return {
            "job_id": task.id,
            "status": "pending",
            "message": "Job submitted successfully",
            "num_urls": len(request.urls),
            "synthesize": request.synthesize
        }
    
    except Exception as e:
        logger.error(f"Error creating URL job: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create job: {str(e)}")


@router.post("/api/jobs/topics", response_model=Dict[str, Any])
async def create_topics_job(request: ScrapeTopicsRequest):
    """
    Create a job to search topics and scrape results.
    
    - **topics**: List of topics/queries to search
    - **max_results**: Maximum results per topic (default: 10)
    - **mode**: Scraper mode (playwright or jina, default: jina)
    - **user_agent_id**: Optional user agent ID
    - **synthesize**: If True, synthesize scraped data with LLM (default: False)
    - **callback_url**: Optional callback URL to receive results
    
    Returns:
        Job ID and status
    """
    try:
        db = get_database()
        
        # Submit Celery task (task will use its own ID)
        task = scrape_topics_task.delay(
            topics=request.topics,
            max_results=request.max_results,
            scraper_mode=request.mode,
            user_agent_id=request.user_agent_id,
            synthesize=request.synthesize
        )
        
        # Create job in database with Celery task ID
        job = db.create_job(
            job_id=task.id,
            topics=request.topics,
            max_results=request.max_results,
            scraper_mode=request.mode,
            user_agent_id=request.user_agent_id,
            callback_url=request.callback_url
        )
        
        logger.info(f"Created topics scrape job: {task.id}")
        
        return {
            "job_id": task.id,
            "status": "pending",
            "message": "Job submitted successfully",
            "topics": request.topics,
            "max_results_per_topic": request.max_results,
            "synthesize": request.synthesize
        }
    
    except Exception as e:
        logger.error(f"Error creating topics job: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create job: {str(e)}")


@router.get("/api/jobs/{job_id}", response_model=Dict[str, Any])
async def get_job_status(job_id: str):
    """
    Get job status and results.
    
    Returns job information including:
    - status: pending, scraping, synthesizing, completed, or failed
    - results: scraped data or synthesized content (when completed)
    - error: error message (if failed)
    """
    try:
        db = get_database()
        job = db.get_job(job_id)
        
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return job
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get job status: {str(e)}")


@router.get("/api/jobs", response_model=Dict[str, Any])
async def list_jobs(limit: int = 100, status: Optional[str] = None):
    """
    List recent jobs.
    
    - **limit**: Maximum number of jobs to return (default: 100)
    - **status**: Optional filter by status (pending, scraping, synthesizing, completed, failed)
    """
    try:
        from src.models.database import JobStatus
        
        db = get_database()
        
        # Convert status string to enum if provided
        status_filter = None
        if status:
            try:
                status_filter = JobStatus(status)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status: {status}. Must be one of: pending, scraping, synthesizing, completed, failed"
                )
        
        jobs = db.list_jobs(limit=limit, status=status_filter)
        
        return {
            "jobs": jobs,
            "count": len(jobs),
            "limit": limit
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing jobs: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to list jobs: {str(e)}")

