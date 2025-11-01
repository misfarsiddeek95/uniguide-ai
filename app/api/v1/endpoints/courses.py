from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
import logging

from app.db.database import get_db
from app.api.v1 import schemas
from app.services import courses as course_service

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/courses", response_model=list[schemas.CourseRead])
async def read_courses(
    university: str | None = Query(None, description="Filter by university name (e.g., 'oxford')"),
    subject: str | None = Query(None, description="Filter by subject (e.g., 'engineering')"),
    db: Session = Depends(get_db)
):
    """
    Retrieve a list of courses, with optional filters for
    university name and subject.
    """
    try:
        courses = course_service.get_filtered_courses(
            db=db, 
            university_name=university, 
            subject_name=subject
        )
        return courses
    except Exception as e:
        logger.error(f"Error fetching courses: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error fetching course data.")