from typing import Type
from pydantic import BaseModel, Field
from typing import Any, Dict
from .base import Tool
from app.integrations.osrm import OSRMClient

class RouteToolInput(BaseModel):
    start: list[float] = Field(..., description="Start coordinates as [longitude, latitude]")
    end: list[float] = Field(..., description="End coordinates as [longitude, latitude]")

class RouteTool(Tool):
    """Tool for calculating routes between coordinates."""
    
    def __init__(self, osrm_client: OSRMClient = None):
        self.osrm_client = osrm_client or OSRMClient()

    @property
    def name(self) -> str:
        return "route_tool"

    @property
    def description(self) -> str:
        return "Calculates a route between a start and end coordinate."

    @property
    def args_schema(self) -> Type[BaseModel]:
        return RouteToolInput

    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        start = input_data.get("start")
        end = input_data.get("end")

        if not start or not end:
            raise ValueError("RouteTool requires 'start' and 'end' coordinates.")

        # Delegate the actual computation to the OSRM integration client
        return await self.osrm_client.get_route(start, end)
