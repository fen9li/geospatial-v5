import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from app.main import app

@patch("app.api.agent.AgentExecutor")
def test_agent_query_endpoint(mock_executor_class):
    # Set up mock executor behavior
    mock_executor_instance = AsyncMock()
    mock_executor_instance.execute_route_workflow.return_value = {
        "response": "Here is the computed route from Sydney to Bondi Beach."
    }
    mock_executor_class.return_value = mock_executor_instance

    with TestClient(app) as client:
        response = client.post(
            "/agent/query",
            json={
                "query": "I need a route from the Sydney Opera House to Bondi Beach."
            }
        )

    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Here is the computed route from Sydney to Bondi Beach."
