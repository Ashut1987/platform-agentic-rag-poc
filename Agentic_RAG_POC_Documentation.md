# Technical Specification & Documentation: Agentic RAG Proof of Concept

This document summarizes the technical components, architectural patterns, and production-grade implementation steps executed to construct a secure, local, and self-correcting **Agentic RAG (Retrieval-Augmented Generation)** system.

---

## 1. Architectural Summary & Evolution
The project successfully transitioned from a standard linear RAG pipeline into an iterative **Agentic Loop** orchestrated using an asymmetric state graph model.

```
[User Query] ──► [Intent Routing Node] ──► [Live Pinecone Retrieval]
                        ▲                              │
                        │                              ▼
                [Query Rewrite] ◄── [Fail] ◄── [Self-RAG Evaluator] ──► [Pass] ──► [Synthesis]
```

---

## 2. Deep-Dive of Used Technologies & Frameworks

### Core Orchestration
*   **LangGraph (v0.2.0+):** Utilized to build a stateful, cyclic multi-agent graph. Unlike linear chains, LangGraph allows the system to define custom state loops, enabling the agent to evaluate its own answers and branch backward dynamically to refine queries if a hallucination or context gap is flagged.

### Large Language Models (LLMs)
All model inference executes locally on your hardware via **Ollama**, ensuring complete data privacy and security.
*   **`llama3.1` (Synthesis Engine):** A high-performance model deployed to handle heavy contextual synthesis, reasoning, and final answer generation.
*   **`phi3` / `qwen2.5` (Critic / Routing Engine):** Lightweight, ultra-fast models used to handle structural logic gates, dynamic routing decisions, and context quality grading with minimal latency overhead.

### Vector Infrastructure
*   **Pinecone (Serverless Tier):** Used as the scalable cloud long-term semantic memory. The database is initialized serverlessly (using AWS infrastructure) to minimize running costs while providing low-latency index updates.

### Observability & Telemetry
*   **Arize Phoenix (with OpenTelemetry):** A production-grade open-source LLM tracing framework. It hooks natively into the LangChain/LangGraph lifecycle to visually monitor the execution steps, node state transitions, raw token payloads, and exact model latencies in a local browser UI (`http://127.0.0.1:6009`).

### Programmatic Quality Analytics
*   **Ragas Framework:** Used to compute quantitative verification matrices (*Faithfulness* and *Answer Relevancy*) using local LLMs to evaluate the factual integrity of generated answers against retrieved documents.

---

## 3. Offline Data Ingestion Workflow & Strategies

To populate the Pinecone index cleanly without risking third-party data leaks or runtime deprecation constraints, the pipeline uses native Python operations paired with localized vector calculations.

### Native Document Extractors
To bypass monolithic library dependencies that generate `DeprecationWarnings`, the pipeline uses standalone, fast extractors directly:
*   **`pypdf`:** Extracts raw string text page-by-page from portable documents.
*   **`docx2txt`:** Programmatically parses Microsoft Word files to cleanly isolate raw textual schemas.

### Chunking Strategy: Hierarchical Recursive Splitting
*   Instead of basic character splitting (which cuts sentences and vital keywords in half), the pipeline utilizes **`RecursiveCharacterTextSplitter`**.
*   **Configuration:** `chunk_size=1000` characters with a `chunk_overlap=200` character sliding window. This parameters matrix ensures paragraphs retain structural coherence, and no vital data drops off between chunk borders.

### Embedding Strategy: Free & Secure Local Vectorization
*   **Model:** Hugging Face’s **`all-MiniLM-L6-v2`** managed via `sentence-transformers`.
*   **Execution:** This model maps chunk text into exactly **384-dimensional dense vectors** natively on your hardware. It is completely free, secure, and authenticated via a personal Hugging Face read token (`HF_TOKEN`) to guarantee high-priority download bandwidth.

---

## 4. Installed Dependencies (`requirements.txt`)
The workspace environment is frozen to satisfy strict system version alignment across Windows configurations:

```text
pinecone[grpc]
arize-phoenix>=4.0.0
openinference-instrumentation-langchain
langchain>=0.3.0
langgraph>=0.2.0
langchain-ollama>=0.2.0
langchain-huggingface>=0.0.3
langchain-text-splitters>=0.3.0
pypdf>=4.0.0
docx2txt>=0.8
sentence-transformers>=3.0.0
openai==1.109.1
datasets>=2.14.0
ragas>=0.2.0
python-dotenv>=1.0.0
```

---
*This is for informational purposes only. For medical advice or diagnosis, consult a professional. AI responses may include mistakes.*
