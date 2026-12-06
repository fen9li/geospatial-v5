from langchain_core.tools import StructuredTool
from app.tools.base import Tool

def create_langchain_tool(tool: Tool) -> StructuredTool:
    """
    Converts a custom geospatial Tool instance into a LangChain StructuredTool.
    """
    def _sync_wrapper(**kwargs):
        raise NotImplementedError(f"The tool '{tool.name}' only supports async execution.")

    async def _async_wrapper(**kwargs):
        # LangChain unpacks the Pydantic schema into kwargs.
        # Our custom tools expect a single 'input_data' dictionary.
        return await tool.execute(kwargs)

    return StructuredTool.from_function(
        func=_sync_wrapper,
        coroutine=_async_wrapper,
        name=tool.name,
        description=tool.description,
        args_schema=getattr(tool, "args_schema", None),
    )