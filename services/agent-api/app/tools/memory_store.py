from typing import Type
from pydantic import BaseModel, Field
from typing import Any, Dict
import json
import logging
from .base import Tool
from app.integrations.postgis import get_pool

logger = logging.getLogger(__name__)

class MemoryStoreInput(BaseModel):
    start: list[float] = Field(..., description="Start coordinates as [longitude, latitude]")
    end: list[float] = Field(..., description="End coordinates as [longitude, latitude]")
    distance: float = Field(..., description="Total route distance in meters")
    duration: float = Field(..., description="Total route duration in seconds")
    geometry: str = Field(..., description="LineString geometry representing the route")
    source: str = Field(..., description="Source of the route computation (e.g. osrm)")

class MemoryStoreTool(Tool):
    """Tool for storing computed routes into spatial memory."""
    
    @property
    def name(self) -> str:
        return "memory_store_tool"

    @property
    def description(self) -> str:
        return "Stores computed routes into spatial memory (PostGIS)."

    @property
    def args_schema(self) -> Type[BaseModel]:
        return MemoryStoreInput

    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        start = input_data.get("start")
        end = input_data.get("end")
        geometry = input_data.get("geometry")
        distance = input_data.get("distance", 0)
        duration = input_data.get("duration", 0)

        if not all([start, end, geometry]):
            logger.warning(f"MemoryStoreTool missing fields. Input keys: {list(input_data.keys())}")
            return {"stored": False, "error": "Missing required fields (start, end, geometry)"}

        pool = await get_pool()
        
        # Coordinates are expected as [lat, lon]
        start_wkt = f"POINT({start[1]} {start[0]})"
        end_wkt = f"POINT({end[1]} {end[0]})"
        
        # Handle geometry flexibly depending on whether route_tool returned Dict (GeoJSON) or string
        geom_str = json.dumps(geometry) if isinstance(geometry, dict) else str(geometry)
        geom_func = "ST_GeomFromGeoJSON($3)" if "{" in geom_str else "ST_GeomFromText($3)"
        
        try:
            async with pool.acquire() as conn:
                await conn.execute(f"""
                    INSERT INTO routes (start_point, end_point, geometry, distance, duration)
                    VALUES (
                        ST_SetSRID(ST_GeomFromText($1), 4326),
                        ST_SetSRID(ST_GeomFromText($2), 4326),
                        ST_SetSRID({geom_func}, 4326),
                        $4, $5
                    )
                """, start_wkt, end_wkt, geom_str, distance, duration)
            return {"stored": True}
        except Exception as e:
            logger.error(f"Error storing route: {e}")
            return {"stored": False, "error": str(e)}
