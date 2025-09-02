import asyncio
import colorlog
import aiohttp
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import JSONResponse
import uvicorn
import logging
from typing import List, Dict
from datetime import datetime
from contextlib import asynccontextmanager

def setup_logger():
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        log_colors={
            'DEBUG': 'cyan',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    ))
    
    logger = colorlog.getLogger("slm-load-balancer")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    # Remove default handlers to avoid double logging
    logger.propagate = False
    
    return logger

# Replace the existing logger setup with this
logger = setup_logger()

# Configuration
SERVERS = [
    {"url": "http://localhost:8080/v1/chat/completions", "busy": False, "id": 1},
    {"url": "http://localhost:8001/v1/chat/completions", "busy": False, "id": 2}
]

# Request queue
request_queue = asyncio.Queue()

# Statistics
stats = {
    "total_requests": 0,
    "processed_requests": 0,
    "queued_requests": 0,
    "server_usage": {1: 0, 2: 0},
    "start_time": datetime.now().isoformat()
}

# Use lifespan instead of on_event (fixes deprecation warning)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the queue processor at startup
    task = asyncio.create_task(process_queue())
    logger.info("Load balancer started")
    yield
    # Cleanup code here when the app shuts down
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        logger.info("Queue processor task cancelled in Load Balancer.")

app = FastAPI(title="SLM Load Balancer", lifespan=lifespan)

# Add a global variable to track the last used server
last_used_server_index = -1

async def process_queue():
    """Background task to process the request queue"""
    global last_used_server_index
    
    while True:
        if request_queue.empty():
            await asyncio.sleep(0.1)
            continue
        
        # Get request data from queue
        req_data = await request_queue.get()
        body_data = req_data["body"]
        response_future = req_data["response_future"]
        
        # Log server status
        for server in SERVERS:
            logger.debug(f"URL: {server['url']}, Busy: {server['busy']}")
        
        # Find available server using round-robin approach
        available_server = None
        attempts = 0
        max_attempts = len(SERVERS)
        
        while available_server is None and attempts < max_attempts:
            # Rotate to next server
            last_used_server_index = (last_used_server_index + 1) % len(SERVERS)
            
            # Check if this server is available
            if not SERVERS[last_used_server_index]["busy"]:
                available_server = SERVERS[last_used_server_index]
                available_server["busy"] = True
                logger.info(f"Selected server {available_server['id']} for processing . URL: {available_server['url']}")
                break
            
            attempts += 1
            
        # If no server is available after checking all, wait and try again
        if available_server is None:
            # logger.warning("All servers busy, waiting...")
            # Put the request back in the queue
            await request_queue.put(req_data)
            await asyncio.sleep(3)
            continue
        
        # Process the request in a separate task to allow parallel processing
        asyncio.create_task(process_request(available_server, body_data, response_future))
        
        # Mark task as done in the queue
        request_queue.task_done()

async def process_request(server, body_data, response_future):
    """Process a single request with the given server"""
    try:
        # Forward request to the server
        async with aiohttp.ClientSession() as session:
            logger.info(f"Sending request to {server['url']}")
            async with session.post(
                server["url"],
                json=body_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                result = await response.json()
                stats["server_usage"][server["id"]] += 1
                stats["processed_requests"] += 1
                # Set the result to the future
                response_future.set_result((result, response.status))
                logger.info(f"Server {server['id']} completed request successfullyy")
                
    except Exception as e:
        logger.error(f"Error processing request on server {server['id']}: {str(e)}")
        response_future.set_exception(e)
    finally:
        # Mark server as available
        logger.warning(f"Marking server {server['id']} as available")
        server["busy"] = False


@app.post("/v1/chat/completions")
async def proxy_request(request: Request, background_tasks: BackgroundTasks):
    """Handle chat completion requests and distribute to available servers"""
    # Parse request body
    body = await request.json()
    
    # Update stats
    stats["total_requests"] += 1
    stats["queued_requests"] = request_queue.qsize() + 1  # Include this request
    
    # Create a future for the response
    loop = asyncio.get_running_loop()
    response_future = loop.create_future()
    
    # Add to queue
    await request_queue.put({
        "body": body,
        "response_future": response_future
    })
    
    logger.info(f"Added request to queue. Queue size: {request_queue.qsize()}")
    
    # Wait for the response
    try:
        result, status_code = await response_future
        stats["queued_requests"] = request_queue.qsize()
        return JSONResponse(content=result, status_code=status_code)
    except Exception as e:
        logger.error(f"Error handling request: {str(e)}")
        return JSONResponse(
            content={"error": "Internal server error", "details": str(e)},
            status_code=500
        )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "servers": [{"id": s["id"], "busy": s["busy"]} for s in SERVERS],
        "queue_size": request_queue.qsize()
    }

@app.get("/stats")
async def get_stats():
    """Get statistics about the load balancer"""
    current_stats = stats.copy()
    current_stats["uptime_seconds"] = (datetime.now() - datetime.fromisoformat(stats["start_time"])).total_seconds()
    current_stats["queue_current_size"] = request_queue.qsize()
    return current_stats

if __name__ == "__main__":
    # Option 1: Run without reload (works but won't auto-reload on code changes)
    uvicorn.run(app, host="0.0.0.0", port=8000)
