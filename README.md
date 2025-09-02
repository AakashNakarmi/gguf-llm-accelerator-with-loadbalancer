# SLM Load Balancer

A load balancer for Small Language Model servers implemented with FastAPI and asyncio.

## Features

- Round-robin load balancing between multiple SLM servers
- Asynchronous request processing
- Request queuing for handling high traffic
- Health check endpoint
- Statistics endpoint for monitoring

## Project Structure

```
project/
├── README.md
├── requirements.txt
├── main.py
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── balancer.py
│   │   └── queue_processor.py
│   └── utils/
│       ├── __init__.py
│       └── logger.py
└── tests/
    ├── __init__.py
    └── test_balancer.py
```

## Installation

1. Clone the repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage

Run the load balancer:

```
python main.py
```

The service will be available at http://localhost:8000

## API Endpoints

- `POST /v1/chat/completions` - Forward chat completion requests to available SLM servers
- `GET /health` - Check the health status of the load balancer
- `GET /stats` - Get statistics about request handling and server usage

## Configuration

Edit `app/config.py` to configure the target SLM servers.# gguf-llm-accelerator-with-loadbalancer
