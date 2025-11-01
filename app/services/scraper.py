import httpx
import logging
import json
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.db import models

logger = logging.getLogger(__name__)

# Standard headers to mimic a browser
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36 UniGuideAIBot/0.1'
}

def get_entry_summary(course_data: dict) -> str:
    """Helper function to find the best entry requirement summary."""
    try:
        # 1. Try to find A-Level requirements first
        qualifications = course_data.get('options', [{}])[0] \
                                    .get('academicEntryRequirements', {}) \
                                    .get('qualifications', [])
        
        for qual in qualifications:
            if qual.get('qualificationName') == 'A level':
                offer = qual.get('summary', {}).get('offer')
                if offer:
                    return f"A-Level: {offer}"

        # 2. If no A-Level, fall back to UCAS points
        points_min = course_data.get('options', [{}])[0] \
                                .get('academicEntryRequirements', {}) \
                                .get('ucasTariffPointsDisplayMin', 0)
        points_max = course_data.get('options', [{}])[0] \
                                .get('academicEntryRequirements', {}) \
                                .get('ucasTariffPointsDisplayMax', 0)
        
        if points_max > 0:
            if points_min != points_max:
                return f"UCAS Points: {points_min}-{points_max}"
            else:
                return f"UCAS Points: {points_max}"
        
        return "N/A"

    except Exception:
        return "N/A"


async def fetch_and_store_courses(db: Session, university_name: str, subject: str, year: int = 2024):
    """
    Scrapes the UCAS results page by finding and parsing the
    embedded 'serverApp-state' JSON blob.
    """
    logger.info(f"Starting scrape for: {subject} at {university_name}")
    
    # 1. Get or create the University
    university_obj = db.query(models.University).filter(
        models.University.name.ilike(f"%{university_name}%")
    ).first()
    
    if not university_obj:
        logger.info(f"Creating new university: {university_name}")
        university_obj = models.University(name=university_name)
        db.add(university_obj)
        try:
            db.commit()
            db.refresh(university_obj)
        except SQLAlchemyError as e:
            logger.error(f"Database error creating university: {e}")
            db.rollback()
            return

    # 2. Scrape the HTML page to find the JSON blob
    SEARCH_URL = f"https://digital.ucas.com/coursedisplay/results/courses?searchTerm={subject.replace(' ', '+')}"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(SEARCH_URL, headers=HEADERS, follow_redirects=True, timeout=20.0)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find the script tag containing the data
        data_script = soup.find('script', {'id': 'serverApp-state'})
        
        if not data_script:
            logger.error(f"Could not find 'serverApp-state' JSON blob on page: {SEARCH_URL}")
            return

        data = json.loads(data_script.string)
        
        # Navigate the complex JSON object to find the list of courses
        courses_list = data.get('NGRX_STATE', {}) \
                           .get('results', {}) \
                           .get('courses', {}) \
                           .get('courses', [])
        
        if not courses_list:
            logger.warning(f"Found JSON blob, but 'courses' array was empty for subject: {subject}")
            return

        logger.info(f"Found {len(courses_list)} courses in JSON blob for subject: {subject}. Filtering for '{university_name}'...")

        count = 0
        for course_data in courses_list:
            provider_name = course_data.get('provider', {}).get('name', '')
            
            # The search returns all unis, so we must filter for the one we want
            if university_name.lower() not in provider_name.lower():
                continue

            title = course_data.get('courseTitle', 'N/A')
            ucas_code = course_data.get('applicationCode', 'N/A')
            
            # Get the best available entry summary
            summary = get_entry_summary(course_data)

            # Check if this exact course already exists
            exists = db.query(models.Course).filter(
                models.Course.university_id == university_obj.id,
                models.Course.title == title,
                models.Course.ucas_code == ucas_code
            ).first()

            if not exists:
                course = models.Course(
                    title=title,
                    subject=subject,
                    ucas_code=ucas_code,
                    year=year,
                    entry_requirements_summary=summary,
                    university_id=university_obj.id
                )
                db.add(course)
                count += 1
        
        db.commit()
        logger.info(f"Successfully scraped and stored {count} new courses for {university_name}.")

    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error scraping {SEARCH_URL}: {e}")
    except json.JSONDecodeError:
        logger.error(f"Failed to parse JSON from 'serverApp-state' blob.")
    except Exception as e:
        logger.error(f"An error occurred during scraping for {university_name}: {e}", exc_info=True)
    finally:
        db.close()