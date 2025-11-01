from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base

class University(Base):
    __tablename__ = "universities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    courses = relationship("Course", back_populates="university")

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    subject = Column(String(100), index=True)
    ucas_code = Column(String(20))
    year = Column(Integer, nullable=False)
    entry_requirements_summary = Column(Text)
    
    university_id = Column(Integer, ForeignKey("universities.id"))
    university = relationship("University", back_populates="courses")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())