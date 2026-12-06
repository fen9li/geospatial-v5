import pytest
from unittest.mock import patch, Mock
from app.tools.geocode import GeocodeTool

@pytest.fixture
def tool():
    return GeocodeTool()

def test_geocode_tool_properties(tool):
    assert tool.name == "geocode_address_tool"
    assert "latitude and longitude" in tool.description

@pytest.mark.asyncio
@patch("app.tools.geocode.requests.get")
async def test_geocode_tool_success(mock_get, tool):
    # Arrange
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = [
        {
            "lat": "-33.8567844",
            "lon": "151.2152967",
            "display_name": "Sydney Opera House, Bennelong Point, Sydney, NSW, 2000, Australia"
        }
    ]
    mock_get.return_value = mock_response
    input_data = {"address": "Sydney Opera House"}

    # Act
    result = await tool.execute(input_data)

    # Assert
    assert "error" not in result
    assert result["latitude"] == "-33.8567844"
    assert result["longitude"] == "151.2152967"
    assert "Sydney Opera House" in result["full_address"]
    mock_get.assert_called_once()

@pytest.mark.asyncio
@patch("app.tools.geocode.requests.get")
async def test_geocode_tool_not_found(mock_get, tool):
    # Arrange
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = []  # Empty list for a "not found" case
    mock_get.return_value = mock_response

    # Act
    result = await tool.execute({"address": "A Fake Place 12345"})

    # Assert
    assert "error" in result
    assert "Could not find coordinates" in result["error"]

@pytest.mark.asyncio
async def test_geocode_tool_invalid_input(tool):
    # Act
    result = await tool.execute({"wrong_key": "some value"})

    # Assert
    assert "error" in result
    assert "Invalid input" in result["error"]
