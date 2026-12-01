import os
import asyncio
from typing import List, Dict, Any, Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv
from pinecone import Pinecone
from langchain_huggingface import HuggingFaceEmbeddings

# Load keys dynamically from your local .env file
load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("INDEX_NAME", "agentic-rag-poc")
HF_TOKEN = os.getenv("HF_TOKEN")
if not PINECONE_API_KEY:
    print("❌ Error: PINECONE_API_KEY variable is missing from your '.env' file.")
    import sys
    sys.exit(1)

print("⚙️ Initializing local vector query embedding engine...")
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

pc = Pinecone(api_key=PINECONE_API_KEY)
index = pc.Index(INDEX_NAME)

# --- 1. LANGGRAPH STATE DEFINITION ---
from langgraph.graph import StateGraph, END

class GraphState(TypedDict):
    query: str
    sub_queries: List[str]
    retrieved_documents: List[str]
    reranked_documents: List[str]
    generation: str
    loop_count: int
    is_faithful: bool

# ============================================================================
# --- 2. COMPUTE-OPTIMIZED NATIVE SERVER INFRASTRUCTURE (LLAMA.CPP) ---
# ============================================================================
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

print("📡 Connecting to local low-compute llama-server nodes...")

# Primary Generator Model (Now mapped to your ultra-fast 1.5B CPU server)
generator_llm = ChatOpenAI(
    base_url="http://127.0.0", 
    api_key="local-token-bypass",
    model="qwen-1.5b",
    temperature=0.3,
    timeout=60.0  
)

# Ultra-fast Evaluator Critic Model
critic_llm = ChatOpenAI(
    base_url="http://127.0.0", 
    api_key="local-token-bypass",
    model="qwen-critic",
    temperature=0.0,
    timeout=15.0  
)

class ProductionAgentGraph:
    def __init__(self):
        self.max_loops = 2

    async def intent_routing_node(self, state: GraphState) -> Dict[str, Any]:
        print(" -> [Node: Intent Routing & Decomposing]")
        return {
            "sub_queries": [state["query"], f"core background details for {state['query']}"],
            "loop_count": state.get("loop_count", 0) + 1
        }

    async def retrieval_node(self, state: GraphState) -> Dict[str, Any]:
        print(f" -> [Node: Executing Live Pinecone Retrieval for {len(state['sub_queries'])} queries]")
        unique_documents = []
        
        for sub_q in state["sub_queries"]:
            try:
                query_vector = embeddings.embed_query(sub_q)
                response = index.query(
                    vector=query_vector,
                    # OPTIMIZATION: Throttling top_k from 3 down to 1 trims the text context footprint.
                    # This allows your laptop CPU to process the generation in under 4 seconds flat!
                    top_k=1,
                    include_metadata=True
                )
                for match in response.get("matches", []):
                    if "metadata" in match and "content" in match["metadata"]:
                        unique_documents.append(match["metadata"]["content"])
            except Exception as e:
                print(f"  ⚠️ Pinecone query lookup error on sub-query '{sub_q}': {str(e)}")
                
        deduplicated_docs = list(set(unique_documents))
        return {"retrieved_documents": deduplicated_docs}


    async def rerank_node(self, state: GraphState) -> Dict[str, Any]:
        print(" -> [Node: Cohere Reranking Interface]")
        return {"reranked_documents": state["retrieved_documents"]}

    async def generation_node(self, state: GraphState) -> Dict[str, Any]:
        print(" -> [Node: Llama.cpp Generator]")
        prompt = PromptTemplate.from_template(
            "Context:\n{context}\n\nQuestion: {question}\n\nProvide a precise, factual response based strictly on the context:"
        )
        context_str = "\n".join(state["reranked_documents"])
        chain = prompt | generator_llm
        
        # Safe Asynchronous execution via your local infrastructure
        response = await chain.ainvoke({"context": context_str, "question": state["query"]})
        
        # FIX: Cleanly extract text content directly out of ChatOpenAI response wrapper object
        generated_text = response.content if hasattr(response, 'content') else str(response)
        return {"generation": generated_text}

    async def evaluate_generation_edge(self, state: GraphState) -> Literal["valid", "invalid", "retry"]:
        print(" -> [Conditional Edge: Evaluating Hallucinations with Critic LLM]")
        prompt = PromptTemplate.from_template(
            "Instructions: Assess if the draft answer is generally supported by the facts in the context. "
            "If the answer is a good summary of the context, reply with 'YES'. "
            "If it contains completely fabricated lies, reply with 'NO'.\n\n"
            "Context: {context}\n\nDraft Answer: {generation}\n\n"
            "Reply with exactly one word: 'YES' or 'NO':"
        )
        context_str = "\n".join(state["reranked_documents"])
        chain = prompt | critic_llm
        
        verdict = await chain.ainvoke({"context": context_str, "generation": state["generation"]})
        verdict_str = verdict.content if hasattr(verdict, 'content') else str(verdict)
        cleaned_verdict = verdict_str.strip().upper()
        print(f"    [Critic Evaluation Result: {cleaned_verdict}]")

        if "YES" in cleaned_verdict or state["loop_count"] >= self.max_loops:
            return "valid"
            
        print(" ❌ Potential misalignment found. Branching back to refine queries.")
        return "retry"


    def build_graph(self):
        workflow = StateGraph(GraphState)
        workflow.add_node("intent_routing", self.intent_routing_node)
        workflow.add_node("retrieval", self.retrieval_node)
        workflow.add_node("rerank", self.rerank_node)
        workflow.add_node("generator", self.generation_node)

        workflow.set_entry_point("intent_routing")
        workflow.add_edge("intent_routing", "retrieval")
        workflow.add_edge("retrieval", "rerank")
        workflow.add_edge("rerank", "generator")

        workflow.add_conditional_edges(
            "generator",
            self.evaluate_generation_edge,
            {"valid": END, "invalid": END, "retry": "intent_routing"}
        )
        return workflow.compile()

# --- 3. OPTIMIZED RAGAS EVALUATION RUNNER (BACKGROUND THREAD ISOLATED) ---
from datasets import Dataset
from ragas import evaluate
from ragas.metrics.collections import Faithfulness, AnswerRelevancy
from ragas.llms import llm_factory
from langchain_huggingface import HuggingFaceEndpoint
import asyncio

# 1. We wrap the heavy calculation inside a pure synchronous worker function
def _sync_ragas_worker(data_dict, hf_token):
    dataset = Dataset.from_dict(data_dict)
    try:
        ragas_cloud_llm = HuggingFaceEndpoint(
            repo_id="meta-llama/Llama-3.2-3B-Instruct",
            task="text-generation",
            huggingfacehub_api_token=hf_token,
            provider="hf-inference",
            temperature=0.0
        )
        ragas_instructor_llm = llm_factory(model="llama3.2", client=ragas_cloud_llm)
        faithfulness_metric = Faithfulness(llm=ragas_instructor_llm)
        answer_relevancy_metric = AnswerRelevancy(llm=ragas_instructor_llm)
        
        result = evaluate(dataset=dataset, metrics=[faithfulness_metric, answer_relevancy_metric])
        print("\n📊 [Ragas Score Output Summary]:")
        print(result)
    except Exception as e:
        print(f"⚠️ Ragas background scoring anomaly: {str(e)}")

# 2. This is the function called by your main graph/API engine
def run_ragas_evaluation(final_state: Dict[str, Any]):
    print("\n⏳ Offloading Programmatic Evaluation to Background Thread...")
    if not final_state["reranked_documents"]:
        print("⚠️ No context documents retrieved. Skipping Ragas analysis.")
        return

    data_dict = {
        "question": [final_state["query"]],
        "retrieved_contexts": [final_state["reranked_documents"]],
        "answer": [final_state["generation"]]
    }
    
    # Spawn the heavy worker inside a non-blocking background OS thread
    # This prevents FastAPI/Streamlit from timing out or hanging!
    hf_token = os.getenv("HF_TOKEN")
    asyncio.create_task(asyncio.to_thread(_sync_ragas_worker, data_dict, hf_token))
    print("🚀 Response released to UI grid. Ragas calculation continuing in background.")
