from typing import Any, Dict, Optional, List
from .base import Tool
from .geocode import GeocodeTool
from .memory_search import MemorySearchTool
from .route import RouteTool
from .memory_store import MemoryStoreTool
from langchain_core.tools import StructuredTool
from app.agent.bridge import create_langchain_tool

class ToolRegistry:
    """Registry for managing and executing tools."""
    
    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register_defaults(self) -> None:
        """Registers all default built-in tools."""
        self.register(GeocodeTool())
        self.register(MemorySearchTool())
        self.register(RouteTool())
        self.register(MemoryStoreTool())

    def register(self, tool: Tool) -> None:
        """Registers a tool in the registry."""
        if tool.name in self._tools:
            raise ValueError(f"Tool with name '{tool.name}' is already registered.")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """Retrieves a tool by name."""
        return self._tools.get(name)
        
    def list_tools(self) -> List[str]:
        """Lists all registered tool names."""
        return list(self._tools.keys())

    def get_langchain_tools(self) -> List[StructuredTool]:
        """Returns all registered tools converted to LangChain StructuredTools."""
        return [create_langchain_tool(tool) for tool in self._tools.values()]

    async def execute(self, name: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Executes a tool by name with the given input data."""
        tool = self.get(name)
        if not tool:
            raise KeyError(f"Tool '{name}' not found in registry.")
            
        # Execute the tool and return its structured output
        return await tool.execute(input_data)