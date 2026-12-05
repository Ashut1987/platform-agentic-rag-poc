# Technical Specification: Agentic RAG Proof of Concept

This document describes the current proof of concept. It uses a local model endpoint
and embeddings, while Pinecone stores retrieved text and vectors in the cloud. Treat
the indexed corpus as sensitive and review privacy, copyright, and employment terms
before ingesting or publishing documents.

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
Generation and criticism use a local **llama.cpp `llama-server` OpenAI-compatible endpoint**. The default endpoint is `http://127.0.0.1:11435/v1`; the endpoint and served model aliases are configurable through `.env`. The same configured local model alias is used for both roles by default. This is not an Ollama integration.

### Vector Infrastructure
*   **Pinecone (Serverless Tier):** Used as the scalable cloud long-term semantic memory. The database is initialized serverlessly (using AWS infrastructure) to minimize running costs while providing low-latency index updates.

### Observability & Telemetry
The API exposes `/health` and `/ready`; readiness checks Pinecone and the configured local model server. Phoenix tracing is not currently initialized by the application.

### Retrieval and Quality Checks
The graph retrieves up to eight candidates per query, reranks by vector similarity
and query-term overlap, then supplies up to five chunks to generation. A structured
critic checks groundedness, relevance, insufficient evidence, and unsupported
claims. Failed checks trigger a query rewrite once by default; exhausted checks
return an insufficient-evidence response. This is a POC quality gate, not a
measured guarantee against hallucinations.

---

## 3. Offline Data Ingestion Workflow & Strategies

The ingestion command reads `DATA_DIR` (default `./data_source`) and writes to the
configured Pinecone namespace. It uses deterministic SHA-256 document versions and
chunk IDs, skips exact duplicate extracted content, and replaces the managed
namespace on each ingestion run. Keep that namespace dedicated to this application.

### Native Document Extractors
To bypass monolithic library dependencies that generate `DeprecationWarnings`, the pipeline uses standalone, fast extractors directly:
*   **`pypdf`:** Extracts raw string text page-by-page from portable documents.
*   **`docx2txt`:** Programmatically parses Microsoft Word files to cleanly isolate raw textual schemas.

### Chunking Strategy: Hierarchical Recursive Splitting
*   Instead of basic character splitting (which cuts sentences and vital keywords in half), the pipeline utilizes **`RecursiveCharacterTextSplitter`**.
*   **Configuration:** `chunk_size=1000` characters with a `chunk_overlap=200` character sliding window. This parameters matrix ensures paragraphs retain structural coherence, and no vital data drops off between chunk borders.

### Embedding Strategy: Local Vectorization
*   **Model:** Hugging Face’s **`all-MiniLM-L6-v2`** managed via `sentence-transformers`.
*   **Execution:** This model maps chunk text into **384-dimensional dense vectors** on the local machine. The model may need to be downloaded on first use; Pinecone receives both vectors and chunk text metadata.

---

## 4. Dependencies and Evaluation
Install the bounded dependency families from [`requirements.txt`](./requirements.txt)
with `pip install -r requirements.txt`. Runtime evaluation is not run during chat
requests; the former RAGAS background runner was removed because it was not safely
integrated with the API lifecycle. A deterministic batch evaluation
command and dataset remain future work.
