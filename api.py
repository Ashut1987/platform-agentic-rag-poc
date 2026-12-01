import os
import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from app import ProductionAgentGraph

# Initialize FastAPI app engine
app = FastAPI(
    title="Agentic RAG Core Gateway API",
    description="Decoupled production endpoint layer for your portfolio documents pipeline.",
    version="1.0.0"
)

# Instantiate our graph brain structure once at server initialization
agent_system = ProductionAgentGraph()
agent_executor = agent_system.build_graph()

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    query: str
    generation: str
    sub_queries: List[str]
    retrieved_documents: List[str]

# FIX: Thread-isolated worker that safely establishes a dedicated async loop for LangGraph
def _thread_async_graph_worker(query_text: str) -> Dict[str, Any]:
    inputs = {"query": query_text, "loop_count": 0}
    # Create a fresh, isolated async event loop completely separated from the FastAPI thread
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        # Execute the native .ainvoke framework cleanly within its own private sandbox
        return loop.run_until_complete(agent_executor.ainvoke(inputs))
    finally:
        loop.close()

@app.post("/api/v1/query", response_model=QueryResponse)
async def query_agent_endpoint(request: QueryRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query text cannot be empty.")
    
    try:
        print(f"\n📥 REST API Call received. Offloading async graph to private loop thread for: '{request.query}'")
        
        # Offload the execution to a background thread to prevent FastAPI from hanging
        final_state = await asyncio.to_thread(_thread_async_graph_worker, request.query)
        
        print(f"📤 Graph execution finalized successfully. Releasing payload back to UI.")
        return {
            "query": final_state["query"],
            "generation": final_state["generation"],
            "sub_queries": final_state.get("sub_queries", []),
            "retrieved_documents": final_state.get("retrieved_documents", [])
        }
    except Exception as e:
        print(f"❌ Core execution exception: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Agent internal processing failure: {str(e)}")

if __name__ == "__main__":
    # Boot server locally on port 8000 using standard module naming convention
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=False)
