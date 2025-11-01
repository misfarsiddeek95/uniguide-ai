# UniGuide AI - Backend MVP

This project is a FastAPI backend that scrapes, stores, and serves UK university course data.

## 🚀 How to Run

1.  **Prerequisites:**

    - Docker
    - Docker Compose

2.  **Build and Run:**

    - Clone this repository.
    - Ensure the `.env` file exists and is correct.
    - From the project root, run:
      ```bash
      docker-compose up --build
      ```

3.  **Check the API:**
    - The API will be available at `http://localhost:8000`.
    - View the docs at `http://localhost:8000/docs`.
    - The background job will run 10 seconds after startup to populate the database.
    - After ~15 seconds, try querying the API:
      `http://localhost:8000/api/v1/courses?university=Aberystwyth%20University&subject=Mathematics`
