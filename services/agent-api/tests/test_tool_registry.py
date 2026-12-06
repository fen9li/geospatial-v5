import pytest
from typing import Any, Dict
from langchain_core.tools import StructuredTool

from app.tools import Tool, ToolRegistry

# A fake tool implementation for testing purposes
class DummyTool(Tool):
    @property
    def name(self) -> str:
        return "dummy_tool"

    @property
    def description(self) -> str:
        return "A dummy tool for testing."

    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        return {"result": f"Executed with {input_data.get('test_key')}"}


@pytest.fixture
def registry():
    return ToolRegistry()

@pytest.fixture
def dummy_tool():
    return DummyTool()

def test_register_and_get_tool(registry, dummy_tool):
    registry.register(dummy_tool)
    retrieved_tool = registry.get("dummy_tool")
    
    assert retrieved_tool is not None
    assert retrieved_tool.name == "dummy_tool"
    assert retrieved_tool.description == "A dummy tool for testing."

def test_register_duplicate_tool(registry, dummy_tool):
    registry.register(dummy_tool)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(dummy_tool)

def test_register_defaults(registry):
    registry.register_defaults()
    registered_tools = registry.list_tools()
    
    assert "geocode_address_tool" in registered_tools
    assert "route_tool" in registered_tools
    assert registry.get("geocode_address_tool") is not None

def test_get_langchain_tools(registry, dummy_tool):
    registry.register(dummy_tool)
    lc_tools = registry.get_langchain_tools()
    
    assert len(lc_tools) == 1
    assert isinstance(lc_tools[0], StructuredTool)
    assert lc_tools[0].name == "dummy_tool"
    assert lc_tools[0].description == "A dummy tool for testing."

@pytest.mark.anyio
async def test_execute_tool(registry, dummy_tool):
    registry.register(dummy_tool)
    input_data = {"test_key": "test_value"}
    
    result = await registry.execute("dummy_tool", input_data)
    assert result == {"result": "Executed with test_value"}

@pytest.mark.anyio
async def test_execute_missing_tool(registry):
    with pytest.raises(KeyError, match="not found in registry"):
        await registry.execute("non_existent_tool", {})