from fastapi import FastAPI
from contextlib import asynccontextmanager
import asyncio

from app.api.routes import router
from app.core.queue_processor import start_queue_processor
from app.utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the queue processor at startup
    task = asyncio.create_task(start_queue_processor())
    logger.info("Load balancer started")
    yield
    # Cleanup code here when the app shuts down
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        logger.info("Queue processor task cancelled in App.")

def create_app() -> FastAPI:
    """Initialize and configure the FastAPI application"""
    app = FastAPI(
        title="SLM Load Balancer", 
        lifespan=lifespan
    )
    
    # Include routers
    app.include_router(router)
    
    return app