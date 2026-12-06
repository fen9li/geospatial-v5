import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.tools import MemorySearchTool, ToolRegistry

@pytest.fixture
def tool():
    return MemorySearchTool()

def test_memory_search_tool_properties(tool):
    assert tool.name == "memory_search_tool"
    assert "spatial memory" in tool.description

@pytest.mark.anyio
@patch("app.tools.memory_search.get_pool", new_callable=AsyncMock)
async def test_memory_search_tool_execute(mock_get_pool, tool):
    # Mock the connection and fetchrow result
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.fetchrow.return_value = None
    mock_get_pool.return_value = mock_pool

    result = await tool.execute({"start": [0, 0], "end": [1, 1]})
    assert result == {"cache_hit": False, "data": None}
    mock_conn.fetchrow.assert_called_once()

@pytest.mark.anyio
@patch("app.tools.memory_search.get_pool", new_callable=AsyncMock)
async def test_memory_search_tool_in_registry(mock_get_pool, tool):
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.fetchrow.return_value = None
    mock_get_pool.return_value = mock_pool

    registry = ToolRegistry()
    registry.register(tool)
    
    result = await registry.execute("memory_search_tool", {"start": [0, 0], "end": [1, 1]})
    assert result == {"cache_hit": False, "data": None}
