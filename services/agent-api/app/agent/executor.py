import json
import time
from typing import Literal
from langgraph.graph import StateGraph, END
from langchain_core.messages import ToolMessage, HumanMessage
from app.tools import ToolRegistry
from app.agent.planner import Planner, AgentState

class AgentExecutor:
    """
    The Hands / Orchestrator Node.
    Manages the loop between the planner's decisions and physical tool execution.
    """
    def __init__(self, registry: ToolRegistry = None):
        self.registry = registry or ToolRegistry()
        self._register_default_tools()
        
        self.planner = Planner(self.registry)
        self.graph = self._build_graph()

    def _register_default_tools(self):
        from app.tools.memory_search import MemorySearchTool
        from app.tools.route import RouteTool
        from app.tools.memory_store import MemoryStoreTool
        from app.tools.geocode import GeocodeTool

        # Prevent duplicate registration during test loops
        registered_names = self.registry.list_tools()
        tools_to_register = [MemorySearchTool(), RouteTool(), MemoryStoreTool(), GeocodeTool()]
        
        for tool in tools_to_register:
            if tool.name not in registered_names:
                self.registry.register(tool)

    def _build_graph(self):
        workflow = StateGraph(AgentState)
        
        # 1. Define nodes
        workflow.add_node("planner", self.planner.call_planner)
        workflow.add_node("executor", self.execute_tools)
        
        # 2. Define starting point
        workflow.set_entry_point("planner")
        
        # 3. Add conditional routing (Does the LLM want to use a tool?)
        workflow.add_conditional_edges(
            "planner",
            self.should_continue,
            {
                "continue": "executor",
                "end": END
            }
        )
        
        # 4. Tool executor always returns to the planner to evaluate the result
        workflow.add_edge("executor", "planner")
        
        return workflow.compile()

    def should_continue(self, state: AgentState) -> Literal["continue", "end"]:
        """Evaluates the LLM's response to decide graph routing."""
        last_message = state['messages'][-1]
        
        print("\n" + "="*30 + " DEBUG: RAW LLM MESSAGE " + "="*30)
        print(f"Content (Text): {repr(last_message.content)}")
        print(f"Tool Calls Array: {getattr(last_message, 'tool_calls', 'No attribute')}")
        print(f"Invalid Tool Calls: {getattr(last_message, 'invalid_tool_calls', 'No attribute')}")
        print("="*84 + "\n")

        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "continue"
        if hasattr(last_message, "invalid_tool_calls") and last_message.invalid_tool_calls:
            return "continue"
        return "end"

    async def execute_tools(self, state: AgentState) -> dict:
        """Physically runs the requested tools against the registry."""
        last_message = state['messages'][-1]
        
        tool_responses = []
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            
            print(f"\nTOOL CALL: {tool_name}")
            print(f"   args: {json.dumps(tool_args, indent=2)}")
            t0 = time.perf_counter()

            try:
                # Execution happens strictly via the unified ToolRegistry
                result = await self.registry.execute(tool_name, tool_args)
                elapsed = time.perf_counter() - t0
                print(f"   result ({elapsed:.2f}s): {json.dumps(result, indent=2)}")

                # Auto-store route after route_tool — deterministic, no LLM involvement
                if tool_name == "route_tool" and "distance" in result:
                    store_args = {
                        "start": tool_args["start"],
                        "end": tool_args["end"],
                        "distance": result["distance"],
                        "duration": result["duration"],
                        "geometry": result["geometry"],
                        "source": result.get("source", "osrm"),
                    }
                    print(f"\nAUTO-STORE: saving route to PostGIS...")
                    store_result = await self.registry.execute("memory_store_tool", store_args)
                    print(f"   {'success' if store_result.get('stored') else 'failed'} store result: {store_result}")

                # Return a geometry-free summary to the LLM to keep context lean
                llm_result = {k: v for k, v in result.items() if k != "geometry"}
                if "geometry" in result:
                    llm_result["geometry_summary"] = f"{len(result['geometry'].get('coordinates', []))} coordinate points"
                tool_responses.append(
                    ToolMessage(
                        content=json.dumps(llm_result),
                        name=tool_name,
                        tool_call_id=tool_call["id"]
                    )
                )
            except Exception as e:
                elapsed = time.perf_counter() - t0
                print(f"   error ({elapsed:.2f}s): {e}")
                tool_responses.append(
                    ToolMessage(
                        content=f"Error executing {tool_name}: {str(e)}",
                        name=tool_name,
                        tool_call_id=tool_call["id"]
                    )
                )
                
        if hasattr(last_message, "invalid_tool_calls"):
            for invalid_call in last_message.invalid_tool_calls:
                tool_responses.append(
                    ToolMessage(
                        content="Error: Invalid tool call format. Please ensure your arguments match the tool schema.",
                        name=invalid_call.get("name", "unknown_tool"),
                        tool_call_id=invalid_call.get("id", "unknown_id")
                    )
                )

        return {"messages": tool_responses}

    async def execute_route_workflow(self, input_data: dict) -> dict:
        """
        Public execution entry point. 
        Shifting to natural language processing instead of strict JSON structures.
        """
        # Parse intent (E2E testing or API calls)
        if "prompt" in input_data:
            prompt = input_data["prompt"]
        elif "start" in input_data and "end" in input_data:
            prompt = f"Find a route from {input_data['start']} to {input_data['end']}."
        else:
            prompt = str(input_data)

        print("\n" + "="*60)
        print(f"INCOMING QUERY: {prompt}")
        print("="*60)
        t_start = time.perf_counter()

        state = {"messages": [HumanMessage(content=prompt)]}
        final_state = await self.graph.ainvoke(state)

        total = time.perf_counter() - t_start
        response = final_state["messages"][-1].content
        print(f"\nFINAL RESPONSE ({total:.2f}s total): {response}")
        print("="*60 + "\n")
        
        return {
            # Return the LLM's summarized response directly to the user
            "response": response
        }
