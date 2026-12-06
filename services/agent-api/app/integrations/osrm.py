import httpx
import logging

logger = logging.getLogger(__name__)

class OSRMClient:
    def __init__(self, base_url: str = "http://osrm:5000"):
        # Resolves to the 'osrm' container on the docker network
        self.base_url = base_url

    async def get_route(self, start: list[float], end: list[float]) -> dict:
        # System inputs are [lat, lon]. OSRM expects lon,lat format.
        url = f"{self.base_url}/route/v1/driving/{start[1]},{start[0]};{end[1]},{end[0]}?overview=full&geometries=geojson"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                
                if data.get("code") != "Ok":
                    raise ValueError(f"OSRM Error: {data.get('message')}")
                    
                route = data["routes"][0]
                return {
                    "distance": route.get("distance", 0.0),
                    "duration": route.get("duration", 0.0),
                    "geometry": route.get("geometry", ""),
                    "source": "osrm"
                }
        except httpx.HTTPError as e:
            logger.warning(f"OSRM unavailable ({e}), falling back to mock route.")
            # Graceful fallback so the Agent pipeline doesn't crash on connection issues
            return {
                "distance": 1500.5,
                "duration": 350.2,
                # Create a simple straight LineString between the two points
                "geometry": f"LINESTRING({start[1]} {start[0]}, {end[1]} {end[0]})",
                "source": "mock_osrm"
            }
