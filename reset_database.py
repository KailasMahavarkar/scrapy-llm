"""
Script to reset the database schema.
Drops all tables and recreates them.
"""
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

from src.models.database import init_database, Base, get_database
from src.config.settings import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def reset_database():
    """Reset database schema."""
    logger.info(f"Resetting database: {settings.database_url}")
    
    # Initialize connection
    db = init_database(settings.database_url)
    
    # Drop all tables
    logger.info("Dropping all tables...")
    Base.metadata.drop_all(bind=db.engine)
    
    # Create all tables
    logger.info("Creating all tables...")
    Base.metadata.create_all(bind=db.engine)
    
    logger.info("Database reset successfully!")
    db.disconnect()

if __name__ == "__main__":
    # Confirm with user
    print(f"WARNING: This will DELETE ALL DATA in {settings.database_url}")
    response = input("Are you sure? (y/n): ")
    
    if response.lower() == 'y':
        reset_database()
    else:
        print("Operation cancelled.")

