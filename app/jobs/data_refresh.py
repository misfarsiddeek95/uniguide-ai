import logging
from app.db.database import SessionLocal
from app.services.scraper import fetch_and_store_courses

logger = logging.getLogger(__name__)

# List of queries to perform during the background job
JOBS_TO_RUN = [
    {"university_name": "University of South Wales", "subject": "Computer"},
    {"university_name": "University of Aberdeen", "subject": "Engineering"},
    {"university_name": "Aberystwyth University", "subject": "Mathematics"},
]

async def run_data_refresh_job():
    """
    Runs the scraping tasks for all predefined jobs.
    Creates its own DB session.
    """
    logger.info("--- Starting Daily Data Refresh Job ---")
    db = SessionLocal()
    try:
        for job in JOBS_TO_RUN:
            await fetch_and_store_courses(
                db=db,
                university_name=job["university_name"],
                subject=job["subject"]
            )
    except Exception as e:
        logger.error(f"Data refresh job failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()
    
    logger.info("--- Finished Daily Data Refresh Job ---")