import asyncio
import aiohttp
from typing import Dict, Any, Tuple

from app.config import SERVERS, LAST_USED_SERVER_INDEX, STATS
from app.utils.logger import logger

# Global request counter
request_counter = {"value": 0}

async def select_available_server() -> Dict[str, Any]:
    """Find an available server using round-robin approach"""
    global LAST_USED_SERVER_INDEX
    
    available_server = None
    attempts = 0
    max_attempts = len(SERVERS)
    
    while available_server is None and attempts < max_attempts:
        # Rotate to next server
        LAST_USED_SERVER_INDEX = (LAST_USED_SERVER_INDEX + 1) % len(SERVERS)
        
        # Check if this server is available
        if not SERVERS[LAST_USED_SERVER_INDEX]["busy"]:
            available_server = SERVERS[LAST_USED_SERVER_INDEX]
            available_server["busy"] = True
            logger.info(f"Selected server {available_server['id']} for processing #{request_counter['value']+1}. URL: {available_server['url']}")
            break
        
        attempts += 1
        
    return available_server

async def process_request(server: Dict[str, Any], body_data: Dict[str, Any], response_future: asyncio.Future) -> None:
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
                STATS["server_usage"][server["id"]] += 1
                STATS["processed_requests"] += 1
                # Set the result to the future
                response_future.set_result((result, response.status))
                logger.info(f"Server {server['id']} completed request successfully")
    except Exception as e:
        logger.error(f"Error processing request on server {server['id']}: {str(e)}")
        response_future.set_exception(e)
    finally:
        # Mark server as available
        request_counter["value"] += 1
        logger.info(f"Server {server['id']} completed request #{request_counter['value']}")
        
        logger.warning(f"Marking server {server['id']} as available")
        server["busy"] = False