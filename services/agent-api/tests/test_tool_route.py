import pytest
from unittest.mock import AsyncMock, patch
from app.tools import ToolRegistry
from app.tools import RouteTool

@pytest.fixture
def tool():
    return RouteTool()

def test_route_tool_properties(tool):
    assert tool.name == "route_tool"
    assert "route" in tool.description.lower()

@pytest.mark.anyio
@patch("app.integrations.osrm.OSRMClient.get_route", new_callable=AsyncMock)
async def test_route_tool_execute(mock_get_route, tool):
    # 1. Arrange - Setup the mock response
    mock_get_route.return_value = {
        "distance": 1200.5,
        "duration": 300.2,
        "geometry": {"type": "LineString", "coordinates": [[144.9631, -37.8136], [145.0, -37.82]]},
        "source": "osrm"
    }
    
    input_data = {
        "start": [144.9631, -37.8136],
        "end": [145.0000, -37.8200]
    }
    
    # 2. Act
    result = await tool.execute(input_data)
    
    # 3. Assert
    assert result["distance"] == 1200.5
    assert result["source"] == "osrm"
    mock_get_route.assert_called_once_with(input_data["start"], input_data["end"])

@pytest.mark.anyio
@patch("app.integrations.osrm.OSRMClient.get_route", new_callable=AsyncMock)
async def test_route_tool_in_registry(mock_get_route, tool):
    mock_get_route.return_value = {"distance": 1200.5, "source": "osrm"}
    
    registry = ToolRegistry()
    registry.register(tool)
    
    result = await registry.execute("route_tool", {
        "start": [144.9631, -37.8136],
        "end": [145.0000, -37.8200]
    })
    
    assert result["distance"] == 1200.5
