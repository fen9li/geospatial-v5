import requests
from typing import Dict, Any
from pydantic import BaseModel, Field
from .base import Tool

class GeocodeInput(BaseModel):
    address: str = Field(..., description="The natural language address or landmark to geocode (e.g., 'Sydney Opera House', 'Bondi Beach').")

class GeocodeTool(Tool):
    """
    A tool for converting natural language addresses or landmarks into GPS coordinates.
    Uses the free OpenStreetMap Nominatim API.
    """
    args_schema = GeocodeInput

    @property
    def name(self) -> str:
        return "geocode_address_tool"

    @property
    def description(self) -> str:
        return "Useful for finding the latitude and longitude of an address, place, or landmark. Input should be a fully qualified address or well-known landmark name."

    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            validated_input = self.args_schema(**input_data)
            address = validated_input.address
        except Exception as e:
            return {"error": f"Invalid input: {e}"}

        url = "https://nominatim.openstreetmap.org/search"
        headers = {"User-Agent": "GeospatialV1Agent/1.0"}
        params = {"q": address, "format": "json", "limit": 1}

        try:
            # NOTE: Using 'requests' in an async function blocks the event loop.
            # For a high-performance service, this should be replaced with an async library like 'httpx'.
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data:
                lat, lon = data[0].get("lat"), data[0].get("lon")
                return {
                    "latitude": lat,
                    "longitude": lon,
                    "full_address": data[0].get("display_name"),
                    "summary": f"Coordinates for '{address}': lat={lat}, lon={lon}"
                }
            return {"error": f"Could not find coordinates for '{address}'."}
        except requests.exceptions.RequestException as e:
            return {"error": f"An HTTP error occurred: {str(e)}"}
        except Exception as e:
            return {"error": f"An unexpected error occurred: {str(e)}"}
