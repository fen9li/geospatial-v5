from typing import Type
from pydantic import BaseModel, Field
from typing import Any, Dict
import logging
from .base import Tool
from app.integrations.postgis import get_pool

logger = logging.getLogger(__name__)

class MemorySearchInput(BaseModel):
    start: list[float] = Field(..., description="Start coordinates as [longitude, latitude]")
    end: list[float] = Field(..., description="End coordinates as [longitude, latitude]")

class MemorySearchTool(Tool):
    """Tool for searching previously computed routes in spatial memory."""
    
    @property
    def name(self) -> str:
        return "memory_search_tool"

    @property
    def description(self) -> str:
        return "Searches the spatial memory (PostGIS) for previously computed routes."

    @property
    def args_schema(self) -> Type[BaseModel]:
        return MemorySearchInput

    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        start = input_data.get("start")
        end = input_data.get("end")

        if not start or not end:
            return {"cache_hit": False, "data": None, "error": "Missing start or end coordinates"}

        pool = await get_pool()
        
        # Coordinates are expected as [lat, lon]
        start_wkt = f"POINT({start[1]} {start[0]})"
        end_wkt = f"POINT({end[1]} {end[0]})"

        # Tolerance: roughly 10 meters in degrees (~0.0001) for EPSG:4326
        tolerance = 0.0001
        
        try:
            async with pool.acquire() as conn:
                record = await conn.fetchrow("""
                    SELECT distance, duration, ST_AsText(geometry) as geometry
                    FROM routes
                    WHERE ST_DWithin(start_point, ST_SetSRID(ST_GeomFromText($1), 4326), $3)
                      AND ST_DWithin(end_point, ST_SetSRID(ST_GeomFromText($2), 4326), $3)
                    ORDER BY created_at DESC
                    LIMIT 1
                """, start_wkt, end_wkt, tolerance)
                
            if record:
                return {
                    "cache_hit": True,
                    "data": {
                        "distance": float(record["distance"]) if record["distance"] is not None else 0.0,
                        "duration": float(record["duration"]) if record["duration"] is not None else 0.0,
                        "geometry": record["geometry"]
                    }
                }
                
            return {"cache_hit": False, "data": None}
        except Exception as e:
            logger.error(f"Error searching memory: {e}")
            return {"cache_hit": False, "data": None, "error": str(e)}
