"""
FastAPI server for the standalone scraper service.
Runs on port 2000.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import uvicorn

from src.config.settings import settings
from src.models.database import init_database, close_database
from src.api.routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting scraper service...")
    
    # Initialize database
    logger.info(f"Initializing PostgreSQL database...")
    try:
        init_database(settings.database_url)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        logger.error("Make sure PostgreSQL is running and DATABASE_URL is correct in .env")
        raise
    
    logger.info("="*80)
    logger.info("Celery Configuration:")
    logger.info(f"  Broker: {settings.celery_broker_url[:50]}...")
    logger.info(f"  Backend: {settings.celery_result_backend[:50] if settings.celery_result_backend else 'Same as broker'}...")
    logger.info("="*80)
    logger.info("Start Celery worker with:")
    logger.info("  make worker")
    logger.info("  OR")
    logger.info("  celery -A src.workers.celery_app worker --loglevel=info --concurrency=2")
    logger.info("="*80)
    
    yield
    
    # Shutdown
    logger.info("Shutting down scraper service...")
    close_database()


# Create FastAPI app with lifespan
app = FastAPI(
    title="Scraper Service API",
    description="Standalone web scraping and synthesis service",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:4000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:4000",
        "*"  # Allow all for development
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)


@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "Scraper Service",
        "version": "2.0.0",
        "status": "running",
        "endpoints": {
            "scrape_urls": "/api/jobs/urls",
            "scrape_topics": "/api/jobs/topics",
            "get_job": "/api/jobs/{job_id}",
            "list_jobs": "/api/jobs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    # Run with uvicorn
    logger.info(f"Starting server on {settings.host}:{settings.port}")
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        reload_excludes=["venv", "__pycache__", "*.pyc"]
    )
