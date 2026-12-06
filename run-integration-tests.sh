#!/bin/bash

set -euo pipefail

COMPOSE_ARGS=(-f docker/docker-compose.yml)
if [[ "${1:-}" == "--corp" ]]; then
    COMPOSE_ARGS+=(-f docker/docker-compose-corp.yml)
elif [[ $# -gt 0 ]]; then
    echo "Usage: bash run-integration-tests.sh [--corp]" >&2
    exit 2
fi

# 1. Guaranteed Teardown (Triggered on exit, even if tests fail)
cleanup() {
    echo -e "\nTearing down integration environment..."
    docker compose "${COMPOSE_ARGS[@]}" down -v
}
trap cleanup EXIT

# 2. Clean State & Spin Up
echo "================================================="
echo "Building images"
echo "================================================="
docker compose "${COMPOSE_ARGS[@]}" build --no-cache

echo
echo "================================================="
echo "Starting PostGIS and OSRM"
echo "================================================="
docker compose "${COMPOSE_ARGS[@]}" up -d postgis osrm

echo
echo "================================================="
echo "⏳ Waiting for PostGIS extension initialization"
echo "================================================="

while true; do
    # Get the current health status
    STATUS=$(docker inspect --format='{{.State.Health.Status}}' postgis_db 2>/dev/null)

    if [ "$STATUS" = "healthy" ]; then
        break
    elif [ "$STATUS" = "unhealthy" ]; then
        echo "PostGIS healthcheck failed and reported UNHEALTHY!"
        docker compose "${COMPOSE_ARGS[@]}" logs postgis
        exit 1
    fi

    echo "PostGIS is starting up (Status: ${STATUS:-starting})..."
    sleep 10
done

echo "PostGIS is ready!"

echo
echo "================================================="
echo "Starting agent-api"
echo "================================================="

docker compose "${COMPOSE_ARGS[@]}" up -d agent-api

until curl -sf http://localhost:8000/health >/dev/null
do
    echo "Waiting for agent-api..."
    sleep 2
done

echo
echo "================================================="
echo "agent-api status"
echo "================================================="

docker compose "${COMPOSE_ARGS[@]}" ps -a

if docker compose "${COMPOSE_ARGS[@]}" ps -a | grep agent_api | grep -q "Exited"
then
    echo
    echo "agent-api failed to start"
    echo
    docker compose "${COMPOSE_ARGS[@]}" logs agent-api
    exit 1
fi

echo
echo "================================================="
echo "Warming up Ollama model (loading into memory)..."
echo "================================================="
# Fire a dummy request from the test container to force Ollama to load the weights
docker compose "${COMPOSE_ARGS[@]}" run --rm \
    agent-api-test \
    python -c "import urllib.request, json; urllib.request.urlopen(urllib.request.Request('http://ollama:11434/api/generate', data=json.dumps({'model': 'llama3.1:8b', 'prompt': 'hi', 'stream': False}).encode('utf-8'), headers={'Content-Type': 'application/json'}), timeout=300)" >/dev/null || true

echo
echo "================================================="
echo "agent-api logs"
echo "================================================="

docker compose "${COMPOSE_ARGS[@]}" logs --tail=50 agent-api

echo
echo "================================================="
echo "Running integration tests"
echo "================================================="

docker compose "${COMPOSE_ARGS[@]}" run --rm \
    -e RUN_INTEGRATION_TESTS=true \
    agent-api-test \
    pytest tests/integration/ -v -s

echo
echo "================================================="
echo "agent-api logs (Post-Test)"
echo "================================================="

docker compose "${COMPOSE_ARGS[@]}" logs agent-api

# echo
# echo "================================================="
# echo "Clean up"
# echo "================================================="
# 
# docker compose "${COMPOSE_ARGS[@]}" down -v

echo
echo "================================================="
echo "Integration tests completed"
echo "================================================="
