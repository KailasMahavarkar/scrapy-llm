"""
Database models and connection management for job storage.
Uses PostgreSQL with SQLAlchemy.
"""
from sqlalchemy import create_engine, Column, String, Integer, Text, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
import logging
import enum

logger = logging.getLogger(__name__)

Base = declarative_base()


class JobStatus(str, enum.Enum):
    """Job status enumeration."""
    PENDING = "pending"
    SCRAPING = "scraping"  # Job is scraping URLs
    SYNTHESIZING = "synthesizing"  # Job is synthesizing scraped data with LLM
    COMPLETED = "completed"
    FAILED = "failed"


class Job(Base):
    """Job table for storing async job results."""
    __tablename__ = "jobs"

    # Primary key - using Celery task ID as the job_id
    job_id = Column(String(255), primary_key=True, index=True)

    # Job metadata
    topics = Column(JSON, nullable=False)  # List of topics to search
    status = Column(SQLEnum(JobStatus), nullable=False, default=JobStatus.PENDING, index=True)

    # Timestamps
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Request parameters (stored as JSON)
    urls = Column(JSON, nullable=True)  # URLs to scrape
    max_results = Column(Integer, nullable=True)  # Max results per topic
    scraper_mode = Column(String(50), nullable=True)  # playwright or jina
    user_agent_id = Column(Integer, nullable=True)

    # Results for SCRAPE job
    scraped_data_base62 = Column(JSON, nullable=True)  # List of base62 encoded strings (one per result)
    num_sources = Column(Integer, nullable=True)  # Number of successfully scraped sources

    # Results for SCRAPE_SYNTHESIZE job
    synthesized_content = Column(Text, nullable=True)
    llm_metadata = Column(JSON, nullable=True)  # LLM metadata (renamed from 'metadata' to avoid SQLAlchemy conflict)
    sources_count = Column(Integer, nullable=True)

    # Error handling
    error = Column(Text, nullable=True)

    # Callback
    callback_url = Column(String(1000), nullable=True)

    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary."""
        result = {
            "job_id": self.job_id,
            "topics": self.topics,
            "status": self.status.value if self.status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

        # Add elapsed time if completed
        if self.completed_at and self.created_at:
            elapsed = (self.completed_at - self.created_at).total_seconds()
            result["elapsed_seconds"] = elapsed

        # Add job-specific fields based on status
        if self.status == JobStatus.COMPLETED:
            # Always include scraped data if available (for jobs with/without synthesis)
            if self.scraped_data_base62 is not None:
                result["scraped_data_base62"] = self.scraped_data_base62
                result["num_sources"] = self.num_sources

            # Include synthesized content if available
            if self.synthesized_content is not None:
                result["synthesized_content"] = self.synthesized_content
                result["metadata"] = self.llm_metadata  # Return as 'metadata' in API response
                result["sources_count"] = self.sources_count

        # Add error if failed
        if self.status == JobStatus.FAILED and self.error:
            result["error"] = self.error

        return result


class Database:
    """Database connection manager."""

    def __init__(self, database_url: str):
        """
        Initialize database connection.

        Args:
            database_url: PostgreSQL connection URL
        """
        self.database_url = database_url
        self.engine = None
        self.SessionLocal = None

    def connect(self):
        """Connect to database and create tables."""
        logger.info("Connecting to PostgreSQL database...")

        # Create engine with optimized connection pooling for cloud databases
        self.engine = create_engine(
            self.database_url,
            pool_pre_ping=True,  # Verify connections before using
            pool_size=2,  # Reduced from 10 - use fewer connections
            max_overflow=3,  # Reduced from 20 - total max 5 connections
            pool_recycle=3600,  # Recycle connections after 1 hour
            pool_timeout=30,  # Timeout after 30 seconds waiting for connection
            echo=False  # Set to True for SQL query logging
        )

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        # Create tables if they don't exist
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created/verified")

    def disconnect(self):
        """Disconnect from database."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connection closed")

    @contextmanager
    def get_session(self) -> Session:
        """
        Get database session context manager.

        Yields:
            SQLAlchemy session
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def create_job(
        self,
        job_id: str,
        topics: List[str],
        urls: Optional[List[str]] = None,
        max_results: Optional[int] = None,
        scraper_mode: Optional[str] = None,
        user_agent_id: Optional[int] = None,
        callback_url: Optional[str] = None
    ) -> Job:
        """
        Create a new job in database.

        Args:
            job_id: Celery task ID
            topics: List of topics/queries to search
            urls: URLs to scrape
            max_results: Max results per topic
            scraper_mode: Scraper mode
            user_agent_id: User agent ID
            callback_url: Callback URL

        Returns:
            Created Job object
        """
        with self.get_session() as session:
            job = Job(
                job_id=job_id,
                topics=topics,
                status=JobStatus.PENDING,
                urls=urls,
                max_results=max_results,
                scraper_mode=scraper_mode,
                user_agent_id=user_agent_id,
                callback_url=callback_url,
                created_at=datetime.now(timezone.utc)
            )
            session.add(job)
            session.commit()
            session.refresh(job)
            logger.info(f"Created job {job_id} in database")
            return job

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get job by ID.

        Args:
            job_id: Job ID

        Returns:
            Job dict or None
        """
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_id == job_id).first()
            if job:
                # Convert to dict while session is still active
                return job.to_dict()
            return None

    def update_job_status(
        self,
        job_id: str,
        status: JobStatus,
        started_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        error: Optional[str] = None
    ):
        """Update job status."""
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_id == job_id).first()
            if job:
                job.status = status
                if started_at:
                    job.started_at = started_at
                if completed_at:
                    job.completed_at = completed_at
                if error:
                    job.error = error
                session.commit()
                logger.info(f"Updated job {job_id} status to {status.value}")

    def update_scrape_result(
        self,
        job_id: str,
        scraped_data_base62: List[str],
        num_sources: int
    ):
        """Update job with scrape results."""
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_id == job_id).first()
            if job:
                job.status = JobStatus.COMPLETED
                job.completed_at = datetime.now(timezone.utc)
                job.scraped_data_base62 = scraped_data_base62  # Now stores list of base62 strings
                job.num_sources = num_sources
                session.commit()
                logger.info(f"Updated job {job_id} with scrape results")

    def update_synthesis_result(
        self,
        job_id: str,
        synthesized_content: str,
        metadata: Dict[str, Any],
        sources_count: int
    ):
        """Update job with synthesis results."""
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_id == job_id).first()
            if job:
                job.status = JobStatus.COMPLETED
                job.completed_at = datetime.now(timezone.utc)
                job.synthesized_content = synthesized_content
                job.llm_metadata = metadata  # Store in llm_metadata column
                job.sources_count = sources_count
                session.commit()
                logger.info(f"Updated job {job_id} with synthesis results")

    def list_jobs(self, limit: int = 100, status: Optional[JobStatus] = None) -> List[Dict[str, Any]]:
        """
        List recent jobs.

        Args:
            limit: Maximum number of jobs to return
            status: Optional filter by status

        Returns:
            List of Job dicts
        """
        with self.get_session() as session:
            query = session.query(Job).order_by(Job.created_at.desc())
            if status:
                query = query.filter(Job.status == status)
            jobs = query.limit(limit).all()
            # Convert to dicts while session is still active
            return [job.to_dict() for job in jobs]


# Global database instance
_database: Optional[Database] = None


def get_database() -> Database:
    """
    Get global database instance (Singleton).
    Auto-initializes if not already connected.
    """
    global _database
    if _database is None:
        from src.config.settings import settings
        logger.info("Initializing database connection (Singleton)...")
        _database = Database(settings.database_url)
        _database.connect()
    return _database


def init_database(database_url: str):
    """
    Initialize global database instance explicitly.
    Useful for startup checks or overriding URL.
    """
    global _database
    if _database is None:
        _database = Database(database_url)
        _database.connect()
    return _database


def close_database():
    """Close global database instance."""
    global _database
    if _database:
        _database.disconnect()
        _database = None
