import logging
from fastapi import FastAPI
from api.routes import router as recommendation_router

def setup_logging():
    """
    Configures the root logger for the application, ensuring consistent and informative logging.
    """
    # Set the logging level. Use logging.DEBUG for detailed development logs.
    logging.basicConfig(
        level=logging.INFO,  # Default to INFO for production, change to DEBUG for development
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler()]  # Direct logs to the console
    )
    # Suppress verbose logging from third-party libraries to focus on application-specific logs.
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

# --- Main Application Setup ---
setup_logging()  # Initialize logging configuration immediately upon application startup

app = FastAPI(
    title="Storage Recommendation Engine",
    description="An intelligent system leveraging AI to suggest optimal storage plans and organizational strategies.",
    version="1.0.0"
)

app.include_router(recommendation_router, prefix="/api", tags=["Recommendations"])

@app.get("/", tags=["Root"])
def read_root():
    """
    Provides a welcome message for the root endpoint of the API.
    """
    return {"message": "Welcome to the Storage Recommendation Engine API!"}