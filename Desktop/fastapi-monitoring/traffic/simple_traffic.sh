#!/bin/bash

# Simple traffic generator using curl
# Usage: ./simple_traffic.sh [duration_seconds] [requests_per_second]

DURATION=${1:-60}
RPS=${2:-5}
BASE_URL=${3:-"http://localhost:8000"}

echo "🚀 Starting traffic generation for $DURATION seconds at $RPS RPS"
echo "🎯 Target: $BASE_URL"

# Array of endpoints to test
ENDPOINTS=(
    "/"
    "/health" 
    "/ping"
    "/slow"
    "/random"
)

# Function to make a request
make_request() {
    local endpoint=$1
    local start_time=$(date +%s.%N)

    # Make request and capture response
    response=$(curl -s -w "%{http_code},%{time_total}" -o /dev/null "$BASE_URL$endpoint" 2>/dev/null)

    local end_time=$(date +%s.%N)
    local http_code=$(echo $response | cut -d',' -f1)
    local response_time=$(echo $response | cut -d',' -f2)

    echo "$(date '+%H:%M:%S') - $endpoint - $http_code - ${response_time}s"
}

# Function for continuous traffic
generate_traffic() {
    local end_time=$(($(date +%s) + DURATION))
    local request_count=0

    while [ $(date +%s) -lt $end_time ]; do
        # Pick random endpoint
        local endpoint=${ENDPOINTS[$RANDOM % ${#ENDPOINTS[@]}]}

        # Make request in background for parallel execution
        make_request $endpoint &

        ((request_count++))

        # Control rate
        sleep $(echo "scale=3; 1.0 / $RPS" | bc -l)
    done

    # Wait for all background jobs to complete
    wait

    echo "✅ Completed $request_count requests"
}

# Test connectivity first
echo "🔗 Testing connectivity..."
if curl -s --connect-timeout 5 "$BASE_URL/health" > /dev/null; then
    echo "✅ Service is reachable"
    generate_traffic
else
    echo "❌ Cannot reach service at $BASE_URL"
    echo "Make sure the FastAPI service is running!"
    exit 1
fi
