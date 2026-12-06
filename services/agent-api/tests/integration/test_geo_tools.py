import os
import pytest
from app.tools.registry import ToolRegistry

# Prevent these from running during normal unit testing when the API stack isn't up
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS") != "true",
    reason="Skipping. Environment variable RUN_INTEGRATION_TESTS must be true."
)

@pytest.mark.asyncio
async def test_geocode_to_route_integration():
    """
    Integration test that validates the agent's spatial data pipeline:
    1. Geocode a real-world landmark to obtain GPS coordinates.
    2. Pass those coordinates directly into the RouteTool.
    """
    registry = ToolRegistry()
    registry.register_defaults()
    
    # Step 1: Resolve address to coordinates
    geocode_input = {"address": "Sydney Opera House"}
    geocode_result = await registry.execute("geocode_address_tool", geocode_input)
    
    assert "error" not in geocode_result
    assert "latitude" in geocode_result
    assert "longitude" in geocode_result
    
    # Step 2: Extract resolved coordinates and calculate a route (e.g., to Bondi Beach)
    start_coords = [float(geocode_result["longitude"]), float(geocode_result["latitude"])]
    end_coords = [151.27429, -33.89146]  # Bondi Beach (Lon, Lat)
    
    route_input = {"start": start_coords, "end": end_coords}
    route_result = await registry.execute("route_tool", route_input)
    
    assert "error" not in route_result
    assert "distance" in route_result
    assert "duration" in route_result
    assert "geometry" in route_result
