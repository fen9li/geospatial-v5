import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.tools import MemoryStoreTool, ToolRegistry

@pytest.fixture
def tool():
    return MemoryStoreTool()

def test_memory_store_tool_properties(tool):
    assert tool.name == "memory_store_tool"
    assert "memory" in tool.description.lower() or "store" in tool.description.lower()

@pytest.mark.anyio
@patch("app.tools.memory_store.get_pool", new_callable=AsyncMock)
async def test_memory_store_tool_execute(mock_get_pool, tool):
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_get_pool.return_value = mock_pool

    input_data = {
        "start": [144.9631, -37.8136],
        "end": [145.0, -37.82],
        "geometry": "LINESTRING(144.9631 -37.8136, 145.0 -37.82)",
        "distance": 1500.5,
        "duration": 350.2
    }
    
    result = await tool.execute(input_data)
    assert result == {"stored": True}
    mock_conn.execute.assert_called_once()

@pytest.mark.anyio
@patch("app.tools.memory_store.get_pool", new_callable=AsyncMock)
async def test_memory_store_tool_in_registry(mock_get_pool, tool):
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_get_pool.return_value = mock_pool

    registry = ToolRegistry()
    registry.register(tool)
    
    input_data = {
        "start": [144.9631, -37.8136],
        "end": [145.0, -37.82],
        "geometry": "LINESTRING(144.9631 -37.8136, 145.0 -37.82)"
    }
    result = await registry.execute("memory_store_tool", input_data)
    assert result == {"stored": True}
