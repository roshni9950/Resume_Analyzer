"""FastAPI application entrypoint for the resume analyzer backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router


# Create the main FastAPI application and give the backend a descriptive title.
app = FastAPI(
    title="BGV Resume Analyzer API",
    description="Backend API for resume analysis, red-flag detection, and interview preparation.",
)

# Allow a local React frontend to call the backend during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Expose the backend API routes used by the React frontend.
app.include_router(router)


@app.get("/", include_in_schema=False)
async def root():
    """Return a simple backend status message."""

    return {
        "message": "BGV Resume Analyzer API is running",
        "frontend": "Use the React app in the frontend directory.",
    }
