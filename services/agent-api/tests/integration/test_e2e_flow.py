import os
import pytest
import httpx
import json
import time

# Prevent these from running during normal unit testing when the API stack isn't up
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS") != "true",
    reason="Skipping. Environment variable RUN_INTEGRATION_TESTS must be true."
)

# The test container is inside the docker network, so we route to the 'agent-api' service name
API_BASE_URL = os.getenv("API_BASE_URL", "http://agent-api:8000")

@pytest.mark.asyncio
async def test_full_agent_workflow():
    """
    End-to-End test to verify the Agent API interacts correctly with OSRM and PostGIS.
    Requires the full docker-compose stack to be running.
    """
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=1200.0) as client:
        # 1. Verify Health Check
        health_res = await client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json() == {"status": "ok"}

        # 2. Query Route (Cache Miss)
        payload = {
            "query": "Find a route from Flinders Street Station [-37.8183, 144.9671] to Queen Victoria Market [-37.8076, 144.9568]."
        }

        start1 = time.perf_counter()
        res1 = await client.post("/agent/query", json=payload)
        print(time.perf_counter() - start1)
        assert res1.status_code == 200
        data1 = res1.json()
        print(json.dumps(data1, indent=2))
        
        assert "response" in data1
        assert len(data1["response"]) > 0, "Expected a non-empty natural language response from the LLM"
        
        # 3. Query Route Again (Cache Hit)
        start2 = time.perf_counter()
        res2 = await client.post("/agent/query", json=payload)
        print(time.perf_counter() - start2)
        assert res2.status_code == 200
        data2 = res2.json()
        print(json.dumps(data2, indent=2))
        
        assert "response" in data2
        assert len(data2["response"]) > 0, "Expected a non-empty natural language response from the LLM"