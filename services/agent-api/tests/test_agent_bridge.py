import pytest
from pydantic import BaseModel
from langchain_core.tools import StructuredTool

from app.tools import RouteTool
from app.tools.base import Tool
from app.agent.bridge import create_langchain_tool

def test_route_tool_bridge():
    route_tool = RouteTool()
    langchain_tool = create_langchain_tool(route_tool)

    assert isinstance(langchain_tool, StructuredTool)
    assert langchain_tool.name == route_tool.name
    assert langchain_tool.description == route_tool.description
    assert langchain_tool.args_schema == route_tool.args_schema

@pytest.mark.anyio
async def test_tool_bridge_async_execution():
    # A simple dummy tool to test execution keyword-to-dict mapping
    class DummySchema(BaseModel):
        test_key: str

    class DummyTool(Tool):
        @property
        def name(self) -> str: return "dummy"
        
        @property
        def description(self) -> str: return "dummy description"
            
        @property
        def args_schema(self): return DummySchema
            
        async def execute(self, input_data: dict) -> dict:
            return {"result": input_data.get("test_key")}

    lc_tool = create_langchain_tool(DummyTool())
    result = await lc_tool.ainvoke({"test_key": "success"})
    assert result == {"result": "success"}