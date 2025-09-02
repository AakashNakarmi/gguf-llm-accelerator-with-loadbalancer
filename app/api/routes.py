from fastapi import APIRouter, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from datetime import datetime

from app.core.queue_processor import add_to_queue, get_queue_size
from app.utils.logger import logger
from app.config import STATS, SERVERS

router = APIRouter()

@router.post("/v1/chat/completions")
async def proxy_request(request: Request, background_tasks: BackgroundTasks):
    """Handle chat completion requests and distribute to available servers"""
    # Parse request body
    body = await request.json()
    
    # Update stats
    STATS["total_requests"] += 1
    STATS["queued_requests"] = get_queue_size() + 1  # Include this request
    
    # Add to queue and get future
    response_future = await add_to_queue(body)
    
    # Wait for the response
    try:
        result, status_code = await response_future
        STATS["queued_requests"] = get_queue_size()
        return JSONResponse(content=result, status_code=status_code)
    except Exception as e:
        logger.error(f"Error handling request: {str(e)}")
        return JSONResponse(
            content={"error": "Internal server error", "details": str(e)},
            status_code=500
        )

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "servers": [{"id": s["id"], "busy": s["busy"]} for s in SERVERS],
        "queue_size": get_queue_size()
    }

@router.get("/stats")
async def get_stats():
    """Get statistics about the load balancer"""
    current_stats = STATS.copy()
    current_stats["uptime_seconds"] = (datetime.now() - datetime.fromisoformat(STATS["start_time"])).total_seconds()
    current_stats["queue_current_size"] = get_queue_size()
    return current_stats