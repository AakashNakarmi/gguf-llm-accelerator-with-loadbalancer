import asyncio
from typing import Dict, Any

from app.utils.logger import logger
from app.core.balancer import select_available_server, process_request

# Request queue
request_queue = asyncio.Queue()

async def start_queue_processor():
    """Background task to process the request queue"""
    while True:
        if request_queue.empty():
            await asyncio.sleep(0.1)
            continue
        
        # Get request data from queue
        req_data = await request_queue.get()
        body_data = req_data["body"]
        response_future = req_data["response_future"]
        
        # Find available server
        available_server = await select_available_server()
            
        # If no server is available after checking all, wait and try again
        if available_server is None:
            # Put the request back in the queue
            await request_queue.put(req_data)
            await asyncio.sleep(3)
            continue
        
        # Process the request in a separate task to allow parallel processing
        asyncio.create_task(process_request(available_server, body_data, response_future))
        
        # Mark task as done in the queue
        request_queue.task_done()

async def add_to_queue(body: Dict[str, Any]) -> asyncio.Future:
    """Add request to the processing queue and return a future for the result"""
    loop = asyncio.get_running_loop()
    response_future = loop.create_future()
    
    # Add to queue
    await request_queue.put({
        "body": body,
        "response_future": response_future
    })
    
    logger.info(f"Added request to queue. Queue size: {request_queue.qsize()}")
    return response_future

def get_queue_size() -> int:
    """Return the current queue size"""
    return request_queue.qsize()