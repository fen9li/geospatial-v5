import os
import time
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage, SystemMessage
from langchain_ollama import ChatOllama
from langgraph.graph.message import add_messages
from app.tools import ToolRegistry

# The shared state that LangGraph will pass between nodes
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

class Planner:
    """
    The Brain Node.
    Encapsulates LLM logic, deciding what action to take next based on state.
    """
    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        
        # Pull model details from the Docker environment
        llm_base_url = os.getenv("LLM_BASE_URL", "http://ollama:11434")
        ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        
        self.llm = ChatOllama(
            model=ollama_model,
            base_url=llm_base_url,
            temperature=0.0,
        )
        
        # Retrieve the LangChain-compatible tools we bridged in step 3
        self.tools = self.registry.get_langchain_tools()
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        
        self.system_prompt = SystemMessage(content="""You are an AI-orchestrated geospatial routing assistant.
Your goal is to solve spatial problems through tool-based computation.

You follow a strict execution model:
1. If asked to find a route, ALWAYS search memory first using the `memory_search_tool`.
2. If the route is found in memory (cache hit), return a human-readable summary to the user.
3. If the route is NOT found (cache miss), compute it using the `route_tool`, then return a human-readable summary.

CRITICAL INSTRUCTIONS:
- Do NOT perform geospatial computation yourself. Only decide what actions to take and use the tools provided.
- You MUST use the environment's native tool-calling feature.
- NEVER include conversational text or explanations when invoking a tool. If you decide to call a tool, your entire response must ONLY be the tool call, with no preceding or trailing text.
- Always format coordinates as [longitude, latitude] arrays.
""")

    async def call_planner(self, state: AgentState) -> dict:
        """
        The actual node function that LangGraph will execute.
        """
        messages = state['messages']
        
        # Ensure the system prompt dictates the LLM's behavior on every loop
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [self.system_prompt] + messages

        print(f"\nLLM CALL (history: {len(messages)} messages)...")
        t0 = time.perf_counter()
        response = await self.llm_with_tools.ainvoke(messages)
        elapsed = time.perf_counter() - t0

        tool_calls = getattr(response, 'tool_calls', [])
        if tool_calls:
            print(f"    decided to call tools ({elapsed:.2f}s): {[tc['name'] for tc in tool_calls]}")
        else:
            print(f"   final answer ({elapsed:.2f}s)")
        
        return {"messages": [response]}
