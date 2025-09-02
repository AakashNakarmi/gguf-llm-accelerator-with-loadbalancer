from datetime import datetime
from typing import Dict, List

# Server configurations
SERVERS = [
    {"url": "http://localhost:8080/v1/chat/completions", "busy": False, "id": 1},
    {"url": "http://localhost:8001/v1/chat/completions", "busy": False, "id": 2}
]

# Global statistics
STATS = {
    "total_requests": 0,
    "processed_requests": 0,
    "queued_requests": 0,
    "server_usage": {1: 0, 2: 0},
    "start_time": datetime.now().isoformat()
}

# Last used server tracking
LAST_USED_SERVER_INDEX = -1