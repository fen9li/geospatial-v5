import pytest
from unittest.mock import AsyncMock, patch
from langchain_core.messages import AIMessage
from app.agent.executor import AgentExecutor

@pytest.fixture
def executor():
    return AgentExecutor()

def test_executor_initialization(executor):
    # Verify all tools are registered automatically
    registered_tools = executor.registry.list_tools()
    assert "memory_search_tool" in registered_tools
    assert "route_tool" in registered_tools
    assert "memory_store_tool" in registered_tools
    assert "geocode_address_tool" in registered_tools

@pytest.mark.anyio
@patch("app.tools.memory_store.get_pool", new_callable=AsyncMock)
@patch("app.integrations.osrm.OSRMClient.get_route", new_callable=AsyncMock)
async def test_execute_workflow_with_tool_calls(mock_get_route, mock_get_pool, executor):
    mock_get_route.return_value = {
        "distance": 1500.5,
        "duration": 350.2,
        "geometry": {"type": "LineString", "coordinates": [[144.9631, -37.8136], [145.0, -37.82]]},
        "source": "mock_osrm",
    }

    # Mock PostGIS pool for the auto-store triggered by executor after route_tool
    from unittest.mock import MagicMock
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_get_pool.return_value = mock_pool

    # Mock the LLM's thought process (Loop 1: Call Tool -> Loop 2: Final Summary)
    mock_tool_call = AIMessage(
        content="",
        tool_calls=[{"name": "route_tool", "args": {"start": [144.9631, -37.8136], "end": [145.0, -37.82]}, "id": "call_123"}]
    )
    mock_summary = AIMessage(content="Here is your computed route.")
    
    mock_llm = AsyncMock()
    mock_llm.ainvoke.side_effect = [mock_tool_call, mock_summary]
    executor.planner.llm_with_tools = mock_llm

    input_data = {
        "prompt": "Find a route from [144.9631, -37.8136] to [145.0, -37.82]"
    }
    result = await executor.execute_route_workflow(input_data)
    assert "response" in result
    assert result["response"] == "Here is your computed route."
    mock_get_route.assert_awaited_once()
    # Verify auto-store was triggered
    mock_conn.execute.assert_called_once()

@pytest.mark.anyio
async def test_execute_workflow_direct_response(executor):
    # Mock the LLM returning a direct conversational response without any tool calls
    mock_summary = AIMessage(content="I am a geospatial agent. How can I help you today?")
    
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_summary
    executor.planner.llm_with_tools = mock_llm

    input_data = {"prompt": "Hello!"}
    result = await executor.execute_route_workflow(input_data)
    
    assert "response" in result
    assert result["response"] == "I am a geospatial agent. How can I help you today?"
