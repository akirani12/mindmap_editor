"""
FastAPI application entry point for Task Management Backend.
"""
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import tasks_router, ai_router, export_router

# Load environment variables from .env file
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown events."""
    # Startup
    print("Initializing database...")
    init_db()
    print("Database initialized successfully.")
    yield
    # Shutdown
    print("Shutting down application...")


# Create FastAPI application
app = FastAPI(
    title="Task Breaker API",
    description="""
## Task Management Backend API

A hierarchical task management system with AI-powered task breakdown capabilities.

### Features:
- **Task CRUD**: Create, read, update, and delete tasks
- **Hierarchical Structure**: Support for nested subtasks
- **AI Breakdown**: Use OpenAI to automatically break down tasks into subtasks
- **Export**: Export tasks to JSON, Excel, or Markdown formats

### Authentication:
Currently no authentication is required (for development purposes).

### Environment Variables:
- `OPENAI_API_KEY`: Required for AI features
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
# In production, replace "*" with specific origins
cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tasks_router, prefix="/api")
app.include_router(ai_router, prefix="/api")
app.include_router(export_router, prefix="/api")


@app.get("/", tags=["root"])
def root():
    """Root endpoint with API information."""
    return {
        "name": "Task Breaker API",
        "version": "1.0.0",
        "status": "running",
        "docs_url": "/docs",
        "openapi_url": "/openapi.json"
    }


@app.get("/health", tags=["health"])
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
