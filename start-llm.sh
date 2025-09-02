#!/bin/bash

# Directory to store PIDs
mkdir -p .pids

# Function to start a service
start_service() {
    local name=$1
    local cmd=$2
    
    echo "Starting $name..."
    # Run command and redirect output to log files
    $cmd > logs/$name.log 2>&1 &
    
    # Store PID
    local pid=$!
    echo $pid > .pids/$name.pid
    echo "$name started with PID $pid"
}

# Function to stop all services
stop_services() {
    echo "Stopping all services..."
    
    # Kill processes by PID files
    for pid_file in .pids/*.pid; do
        if [ -f "$pid_file" ]; then
            pid=$(cat "$pid_file")
            service_name=$(basename "$pid_file" .pid)
            
            echo "Stopping $service_name (PID: $pid)..."
            kill $pid 2>/dev/null || echo "Process $pid not found"
            rm "$pid_file"
        fi
    done
    
    echo "All services stopped"
    exit 0
}

# Create logs directory
mkdir -p logs

# Set up signal handling for graceful shutdown
trap stop_services INT TERM

# Start services
start_service "server1" "python3 -m llama_cpp.server --config_file config/server1_config.json"
start_service "server2" "python3 -m llama_cpp.server --config_file config/server2_config.json"
start_service "loadbalancer" "python main.py"

echo "All services started. Logs are available in the logs directory."
echo "Press Ctrl+C to stop all services."

# Wait indefinitely
while true; do
    sleep 1
done