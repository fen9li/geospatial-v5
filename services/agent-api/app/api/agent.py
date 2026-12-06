from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Any
from app.agent.executor import AgentExecutor

router = APIRouter(prefix="/agent", tags=["agent"])

class AgentQueryRequest(BaseModel):
    query: str = Field(..., description="Natural language query for the geospatial agent")

class AgentQueryResponse(BaseModel):
    response: str

@router.post("/query", response_model=AgentQueryResponse)
async def agent_query(request: AgentQueryRequest):
    executor = AgentExecutor()
    input_data = {
        "prompt": request.query
    }
    try:
        result = await executor.execute_route_workflow(input_data)
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return AgentQueryResponse(response=result.get("response", "No response generated."))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
