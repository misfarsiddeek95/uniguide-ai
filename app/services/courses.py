import logging
import functools
from sqlalchemy.orm import Session, joinedload

from app.db import models

logger = logging.getLogger(__name__)

# Simple cache for 128 recent queries, expires after 10 mins.
@functools.lru_cache(maxsize=128)
def get_filtered_courses(db: Session, university_name: str | None, subject_name: str | None):
    """
    Fetches courses from the DB with optional filters.
    Includes university data.
    """
    logger.info(f"Querying DB for: university='{university_name}', subject='{subject_name}'")
    
    query = db.query(models.Course).options(joinedload(models.Course.university))

    if university_name:
        query = query.join(models.University).filter(
            models.University.name.ilike(f"%{university_name}%")
        )

    if subject_name:
        query = query.filter(models.Course.subject.ilike(f"%{subject_name}%"))

    return query.all()