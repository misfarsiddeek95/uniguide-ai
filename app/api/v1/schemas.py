from pydantic import BaseModel
from datetime import datetime

# --- University Schemas ---
class UniversityBase(BaseModel):
    name: str

class UniversityCreate(UniversityBase):
    pass

class University(UniversityBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True # Changed from orm_mode

# --- Course Schemas ---
class CourseBase(BaseModel):
    title: str
    subject: str | None = None
    ucas_code: str | None = None
    year: int
    entry_requirements_summary: str | None = None

class CourseCreate(CourseBase):
    pass

# Response model for GET /courses
class CourseRead(CourseBase):
    id: int
    university: UniversityBase # Nest the university info

    class Config:
        from_attributes = True