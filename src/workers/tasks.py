"""
Celery tasks for background job processing.
Two main tasks:
1. scrape_urls_task - Scrape from provided URLs
2. scrape_topics_task - Search topics, combine URLs, then scrape
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from src.workers.celery_app import celery_app
from src.models.database import get_database, init_database, JobStatus
from src.utils.base62 import encode_each_result
from src.config.settings import settings as scraper_settings

logger = logging.getLogger(__name__)

# Global instances
_synthesizer = None
_database_initialized = False


def ensure_database():
    """Ensure database is initialized for worker."""
    global _database_initialized
    if not _database_initialized:
        try:
            get_database()
        except RuntimeError:
            logger.info("Initializing database in Celery worker...")
            init_database(scraper_settings.database_url)
        _database_initialized = True


def get_synthesizer():
    """Get or create synthesizer instance."""
    global _synthesizer
    if _synthesizer is None:
        from src.core.synthesizer import DataSynthesizer
        _synthesizer = DataSynthesizer()
    return _synthesizer


async def _scrape_urls_shared(
    urls: List[str],
    scraper_mode: Optional[str],
    user_agent_id: Optional[int],
    limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Shared logic for scraping URLs.
    Used by both scrape_urls_task and scrape_topics_task.

    Returns:
        List of scraped data dictionaries
    """
    from src.core.scraper import WebScraper
    from src.services.user_agent import user_agent_manager

    # Get user agent if specified
    user_agent = None
    if user_agent_id is not None:
        user_agent = user_agent_manager.get_agent_by_id(user_agent_id)

    # Create scraper
    scraper = WebScraper(
        mode=scraper_mode or scraper_settings.scraper_mode,
        user_agent=user_agent
    )

    try:
        # Scrape URLs in parallel
        # If limit is set, we should stop once we have enough successful results
        if limit:
            scraped_data = []
            # Process in batches of 'max_parallel' to check limit incrementally
            batch_size = scraper_settings.scraper_max_parallel
            for i in range(0, len(urls), batch_size):
                # Check if we already have enough
                if len(scraped_data) >= limit:
                    break
                    
                batch_urls = urls[i:i + batch_size]
                
                # If we need fewer than batch_size to hit limit, we could trim batch_urls
                # But scraping a few extras is fine for parallel efficiency
                
                scrape_results = await scraper.scrape_urls_parallel(batch_urls)
                
                for result in scrape_results:
                    if result.success and result.content:
                        scraped_data.append({
                            "url": result.url,
                            "title": result.title,
                            "content": result.content
                        })
                        if len(scraped_data) >= limit:
                            break
        else:
            # Original behavior: scrape all
            scrape_results = await scraper.scrape_urls_parallel(urls)
            scraped_data = []
            for result in scrape_results:
                if result.success and result.content:
                    scraped_data.append({
                        "url": result.url,
                        "title": result.title,
                        "content": result.content
                    })

    finally:
        # Close scraper
        await scraper.close()

    return scraped_data


@celery_app.task(bind=True, name="src.workers.tasks.scrape_urls_task")
def scrape_urls_task(
    self,
    urls: List[str],
    scraper_mode: Optional[str] = None,
    user_agent_id: Optional[int] = None,
    synthesize: bool = False,
    topic: Optional[str] = None
):
    """
    Celery task to scrape from a list of URLs.
    
    Args:
        urls: List of URLs to scrape
        scraper_mode: Scraper mode (playwright or jina)
        user_agent_id: Optional user agent ID
        synthesize: Whether to synthesize results with LLM
        topic: Optional topic for synthesis context
    """
    # Get job ID from Celery task ID
    job_id = self.request.id
    
    ensure_database()
    db = get_database()
    
    try:
        # Update job status to scraping
        db.update_job_status(
            job_id=job_id,
            status=JobStatus.SCRAPING,
            started_at=datetime.now(timezone.utc)
        )
        
        # Run async scraping
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            scraped_data = loop.run_until_complete(
                _scrape_urls_shared(urls, scraper_mode, user_agent_id)
            )
        finally:
            loop.close()
        
        logger.info(f"Job {job_id}: Scraped {len(scraped_data)}/{len(urls)} URLs successfully")
        
        if not scraped_data:
            db.update_job_status(
                job_id=job_id,
                status=JobStatus.FAILED,
                completed_at=datetime.now(timezone.utc),
                error="No content scraped from any URL"
            )
            return {"status": "failed", "error": "No content scraped"}
        
        # If synthesize flag is True, synthesize the scraped data
        if synthesize:
            db.update_job_status(
                job_id=job_id,
                status=JobStatus.SYNTHESIZING
            )
            
            synthesizer = get_synthesizer()
            
            # Use provided topic or generate one from URLs
            synthesis_topic = topic or f"Content from {len(scraped_data)} sources"
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                synthesized_content, metadata = loop.run_until_complete(
                    synthesizer.synthesize_scraped_data(
                        scraped_data=scraped_data,
                        topic=synthesis_topic
                    )
                )
            finally:
                loop.close()
            
            # Update database with synthesis result
            db.update_synthesis_result(
                job_id=job_id,
                synthesized_content=synthesized_content,
                metadata=metadata,
                sources_count=len(scraped_data)
            )
            
            logger.info(f"Job {job_id}: Synthesis completed")
            # Return only reference to job
            return {
                "job_id": job_id,
                "status": "completed",
                "type": "synthesis"
            }
        else:
            # Just return scraped data without synthesis
            # Encode each result separately
            scraped_data_base62 = encode_each_result(scraped_data)
            
            # Update database with scrape result
            db.update_scrape_result(
                job_id=job_id,
                scraped_data_base62=scraped_data_base62,
                num_sources=len(scraped_data)
            )
            
            logger.info(f"Job {job_id}: Scrape completed (no synthesis)")
            # Return only reference to job
            return {
                "job_id": job_id,
                "status": "completed",
                "type": "scrape"
            }
    
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}", exc_info=True)
        db.update_job_status(
            job_id=job_id,
            status=JobStatus.FAILED,
            completed_at=datetime.now(timezone.utc),
            error=str(e)
        )
        return {"job_id": job_id, "status": "failed", "error": str(e)}


@celery_app.task(bind=True, name="src.workers.tasks.scrape_topics_task")
def scrape_topics_task(
    self,
    topics: List[str],
    max_results: int = 10,
    scraper_mode: Optional[str] = None,
    user_agent_id: Optional[int] = None,
    synthesize: bool = False
):
    """
    Celery task to search topics, combine URLs, then scrape.
    
    Args:
        topics: List of topics to search
        max_results: Max results per topic
        scraper_mode: Scraper mode (playwright or jina)
        user_agent_id: Optional user agent ID
        synthesize: Whether to synthesize results with LLM
    """
    # Get job ID from Celery task ID
    job_id = self.request.id
    
    ensure_database()
    db = get_database()
    
    try:
        # Update job status to scraping
        db.update_job_status(
            job_id=job_id,
            status=JobStatus.SCRAPING,
            started_at=datetime.now(timezone.utc)
        )
        
        from src.services.search import SearchEngine
        
        # Search all topics in parallel
        search_engine = SearchEngine()
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            # Create search tasks for all topics at once
            # We request max_results for EACH topic to ensure we have enough candidates
            logger.info(f"Job {job_id}: Searching {len(topics)} topics in parallel")
            
            search_tasks = [
                search_engine.search(topic, max_results) 
                for topic in topics
            ]
            
            # Execute all searches concurrently
            all_search_results = loop.run_until_complete(
                asyncio.gather(*search_tasks, return_exceptions=True)
            )
            
            # Process results in order of topics (priority)
            unique_urls = []
            seen_urls = set()
            
            # Exhaustively collect URLs from all topics
            for i, topic in enumerate(topics):
                result = all_search_results[i]
                
                # Handle potential exceptions
                if isinstance(result, Exception):
                    logger.error(f"Job {job_id}: Error searching for topic '{topic}': {result}")
                    continue
                    
                # Extract URLs from this topic's results
                topic_urls = [r["url"] for r in result]
                logger.info(f"Job {job_id}: Topic '{topic}' returned {len(topic_urls)} results")
                
                # Add unique URLs
                for url in topic_urls:
                    if url not in seen_urls:
                        seen_urls.add(url)
                        unique_urls.append(url)
            
            logger.info(f"Job {job_id}: Collected {len(unique_urls)} total unique candidates from {len(topics)} topics")
            
            # Optional: Limit candidates passed to scraper if it's absurdly high to save resources
            # But if you want exhaustive, we keep them all. 
            # Let's just cap it reasonably high (e.g. 50) to prevent abuse if max_results is small
            # But if max_results is large, we allow more.
            safe_limit = max(scraper_settings.max_search_candidates, max_results * 2)
            if len(unique_urls) > safe_limit:
                 logger.info(f"Job {job_id}: Capping candidates at {safe_limit} (found {len(unique_urls)})")
                 unique_urls = unique_urls[:safe_limit]
                
        finally:
            loop.close()
        
        if not unique_urls:
            db.update_job_status(
                job_id=job_id,
                status=JobStatus.FAILED,
                completed_at=datetime.now(timezone.utc),
                error="No URLs found from search"
            )
            return {"status": "failed", "error": "No URLs found"}
        
        # Scrape URLs
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            scraped_data = loop.run_until_complete(
                _scrape_urls_shared(
                    urls=unique_urls, 
                    scraper_mode=scraper_mode, 
                    user_agent_id=user_agent_id,
                    limit=max_results  # Pass limit here
                )
            )
            
            # Trim to requested max_results (just in case)
            if len(scraped_data) > max_results:
                logger.info(f"Job {job_id}: Trimming {len(scraped_data)} results to requested {max_results}")
                scraped_data = scraped_data[:max_results]
                
        finally:
            loop.close()
        
        logger.info(f"Job {job_id}: Scraped {len(scraped_data)}/{len(unique_urls)} URLs successfully")
        
        if not scraped_data:
            db.update_job_status(
                job_id=job_id,
                status=JobStatus.FAILED,
                completed_at=datetime.now(timezone.utc),
                error="No content scraped from any URL"
            )
            return {"status": "failed", "error": "No content scraped"}
        
        # If synthesize flag is True, synthesize the scraped data
        if synthesize:
            db.update_job_status(
                job_id=job_id,
                status=JobStatus.SYNTHESIZING
            )
            
            synthesizer = get_synthesizer()
            
            # Use topics as the synthesis topic
            synthesis_topic = " + ".join(topics)
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                synthesized_content, metadata = loop.run_until_complete(
                    synthesizer.synthesize_scraped_data(
                        scraped_data=scraped_data,
                        topic=synthesis_topic
                    )
                )
            finally:
                loop.close()
            
            # Update database with synthesis result
            db.update_synthesis_result(
                job_id=job_id,
                synthesized_content=synthesized_content,
                metadata=metadata,
                sources_count=len(scraped_data)
            )
            
            logger.info(f"Job {job_id}: Synthesis completed")
            # Return only reference to job
            return {
                "job_id": job_id,
                "status": "completed",
                "type": "synthesis"
            }
        else:
            # Just return scraped data without synthesis
            # Encode each result separately
            scraped_data_base62 = encode_each_result(scraped_data)
            
            # Update database with scrape result
            db.update_scrape_result(
                job_id=job_id,
                scraped_data_base62=scraped_data_base62,
                num_sources=len(scraped_data)
            )
            
            logger.info(f"Job {job_id}: Scrape completed (no synthesis)")
            # Return only reference to job
            return {
                "job_id": job_id,
                "status": "completed",
                "type": "scrape"
            }
    
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}", exc_info=True)
        db.update_job_status(
            job_id=job_id,
            status=JobStatus.FAILED,
            completed_at=datetime.now(timezone.utc),
            error=str(e)
        )
        return {"job_id": job_id, "status": "failed", "error": str(e)}
