import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.v1.endpoints import courses
from app.db.database import Base, engine, SessionLocal
from app.jobs.data_refresh import run_data_refresh_job

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Setup the scheduler
scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    logger.info("Starting up UniGuide AI...")
    
    # Create database tables
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    
    # --- Start the scheduler ---
    # Add the daily job
    scheduler.add_job(
        run_data_refresh_job,
        "interval",
        days=1,
        id="daily_data_refresh",
        replace_existing=True
    )
    
    # Add a job to run once, 10 seconds after startup
    run_time = datetime.now() + timedelta(seconds=10)
    scheduler.add_job(
        run_data_refresh_job,
        "date",
        run_date=run_time,
        id="initial_data_load"
    )
    
    scheduler.start()
    logger.info("Scheduler started. Initial data load scheduled.")
    
    yield
    
    # --- Shutdown ---
    logger.info("Shutting down...")
    scheduler.shutdown()

# Initialize the FastAPI app
app = FastAPI(
    title="UniGuide AI",
    description="API for UK University Course Data",
    version="0.1.0",
    lifespan=lifespan
)

# --- Error Handling ---
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": "Validation error", "errors": exc.errors()},
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )

# --- API Routers ---
app.include_router(courses.router, prefix="/api/v1", tags=["Courses"])

@app.get("/", tags=["Health"])
async def read_root():
    return {"status": "UniGuide AI is running!"}