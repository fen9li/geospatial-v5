import asyncio
import json
from app.tools import ToolRegistry

async def main():
    print("Initializing ToolRegistry...")
    registry = ToolRegistry()
    registry.register_defaults()
    
    print(f" Registered custom tools: {registry.list_tools()}")
    
    print("\nGenerating LangChain Tools via Bridge...")
    lc_tools = registry.get_langchain_tools()
    
    print(f"Generated {len(lc_tools)} LangChain tools.\n")
    
    for tool in lc_tools:
        print(f"Tool Name: {tool.name}")
        print(f"   Description: {tool.description}")
        print(f"   Args Schema: {json.dumps(tool.args_schema.model_json_schema(), indent=2) if tool.args_schema else 'None'}")
        print("-" * 40)

if __name__ == "__main__":
    asyncio.run(main())