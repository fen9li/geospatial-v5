import pytest
from unittest.mock import Mock, patch
from app.integrations.osrm import OSRMClient

@pytest.fixture
def client():
    # We use a dummy URL for testing to ensure it doesn't accidentally hit a real server
    return OSRMClient(base_url="http://test-osrm:5000")

@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_get_route_success(mock_get, client):
    # 1. Arrange: Mock the HTTP response from OSRM
    mock_response = Mock()
    mock_response.raise_for_status = Mock()
    mock_response.json.return_value = {
        "code": "Ok",
        "routes": [
            {
                "distance": 1500.5,
                "duration": 350.2,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[144.9631, -37.8136], [145.0, -37.82]]
                }
            }
        ]
    }
    mock_get.return_value = mock_response

    start = [-37.8136, 144.9631]
    end = [-37.82, 145.0]
    
    # 2. Act
    result = await client.get_route(start, end)
    
    # 3. Assert
    assert result["distance"] == 1500.5
    assert result["duration"] == 350.2
    assert result["source"] == "osrm"
    
    # Verify it constructed the URL correctly (lon,lat order)
    expected_url = "http://test-osrm:5000/route/v1/driving/144.9631,-37.8136;145.0,-37.82?overview=full&geometries=geojson"
    mock_get.assert_called_once_with(expected_url)

@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_get_route_api_error(mock_get, client):
    # 1. Arrange: Mock an OSRM error response (e.g., points too far apart, unable to route)
    mock_response = Mock()
    mock_response.raise_for_status = Mock()
    mock_response.json.return_value = {
        "code": "NoRoute",
        "message": "No route found between points",
    }
    mock_get.return_value = mock_response

    # 2 & 3. Act & Assert: Verify it raises our custom exception
    with pytest.raises(Exception, match="OSRM Error: No route found between points"):
        await client.get_route([0, 0], [1, 1])
