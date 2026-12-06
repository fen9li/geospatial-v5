import os
import pytest
from app.tools.registry import ToolRegistry

# Prevent these from running during normal unit testing when the API stack isn't up
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS") != "true",
    reason="Skipping. Environment variable RUN_INTEGRATION_TESTS must be true."
)

@pytest.mark.asyncio
async def test_memory_tools_database_integration():
    """
    Integration test to ensure memory tools can successfully 
    save records to and search records from the PostGIS database directly.
    """
    registry = ToolRegistry()
    registry.register_defaults()

    # 1. Define dummy coordinates (Lat, Lon)
    start_coord = [-37.8100, 144.9600]
    end_coord = [-37.8200, 145.0000]

    # Dummy GeoJSON geometry simulating what RouteTool would return
    dummy_geometry = {
        "type": "LineString",
        "coordinates": [
            [144.9600, -37.8100],
            [145.0000, -37.8200]
        ]
    }

    # 2. Test Storing to Database
    store_payload = {
        "start": start_coord,
        "end": end_coord,
        "geometry": dummy_geometry,
        "distance": 9999.5,
        "duration": 555.2
    }
    
    store_result = await registry.execute("memory_store_tool", store_payload)
    assert store_result.get("stored") is True, f"Failed to store route: {store_result.get('error')}"

    # 3. Test Searching from Database
    search_payload = {
        "start": start_coord,
        "end": end_coord
    }
    
    search_result = await registry.execute("memory_search_tool", search_payload)
    assert search_result.get("cache_hit") is True, f"Failed to retrieve stored route: {search_result.get('error')}"
    
    data = search_result.get("data", {})
    assert data.get("distance") == 9999.5
    assert data.get("duration") == 555.2
    # The database normalizes the geometry and returns it in WKT format
    assert "LINESTRING" in data.get("geometry", "")