# Production-Grade Local Agentic RAG Proof of Concept (POC)

An enterprise-grade, local-first **Agentic RAG (Retrieval-Augmented Generation) System** built to parse multi-format documentation portfolio data, handle semantic contextual indexing securely on your local hardware, and run cyclic execution graphs utilizing an automated critique loop to eliminate model hallucinations.

---

## 🏗️ Technical Architecture Highlights

### 1. Ingestion Engine Pipeline (`ingest.py`)
* **Abstractions Removed:** Bypassed old monolithic dependencies by utilizing direct, native Python `os.walk` handlers.
* **Multi-Format Native Extractors:** Parses `.txt` natively, extractions from `.pdf` documents via `pypdf`, and reads `.docx` Microsoft Word files natively using `docx2txt`.
* **Hierarchical Text Chunking:** Implements LangChain's `RecursiveCharacterTextSplitter` configured with a sliding window of `chunk_size=1000` characters and `chunk_overlap=200` paragraph overlap buffers to ensure context continuity.
* **Cost-Effective Local Embeddings:** Transforms raw document fragments into 384-dimensional dense vectors using a local HuggingFace `all-MiniLM-L6-v2` instance running on your machine for zero cost.

### 2. Runtime Execution Machine (`app.py`)
* **State Machine Coordination:** Managed using **LangGraph** to process data transitions through an asymmetric cyclic thread loop state object.
* **Intent Query Decomposition:** Breaks the target user question down into distinct variations to retrieve context from Pinecone comprehensively.
* **Live Vector Cloud Querying:** Generates vectors for questions on the fly and matches them against your cloud **Pinecone Serverless Index**, extracting readable plain text directly out of the matched vector metadata payloads.
* **Self-RAG Alignment Check:** Employs a local Critic LLM to run an automated check post-generation. If a contradiction or hallucination is flagged, it rejects the draft, refines search keywords, and loops back to query Pinecone again.
* **Programmatic Quality Assessment:** Uses the modern **Ragas** factory client wrapper to generate mathematical score evaluations for *Faithfulness* and *Answer Relevancy*.

---

## 🛠️ Environment Prerequisites

### 1. System Requirements & Global Packages
* Installed Python 3.11 or newer.
* Downloaded and running the local inference engine from [Ollama.com](https://ollama.com).

### 2. Download the System Models
Open your terminal window and download the required open-source generation and evaluation model weights:
```bash
# Core Synthesis Model
ollama pull llama3.1

# Ultra-Lightweight high-performance Critic model (Optimized for low RAM footprint)
ollama pull qwen2.5:0.5b
```

---

## 🚀 Setup & Execution Guide

### 1. Synchronize the Dependencies
Clone or open your project workspace folder, initialize a Python virtual environment, and install the complete frozen package requirements blueprint simultaneously:
```bash
python -m venv venv
# Activate on Windows:
.\venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Setup your Configuration Variables (`.env`)
Create a file named exactly `.env` in your project root folder and save your deployment parameters:
```env
PINECONE_API_KEY=your_secret_pinecone_cloud_key_here
INDEX_NAME=agentic-rag-poc
DATA_DIR=data_source
HF_TOKEN=your_free_hugging_face_access_token_here
```

### 3. Run Ingestion Pipeline Workflow
Drop your resumes, policy docs, and files inside your `data_source/` directory folder, and kick off the indexing process:
```bash
python ingest.py
```

### 4. Run Live Agentic Engine Query
Execute the main application graph to communicate with your live database context:
```bash
python app.py
```

---

## 📊 Evaluation & Verification Capabilities
* **Tracing UI Panel:** Run `phoenix serve` in an alternate terminal window to view detailed runtime logs and check latency tracking profiles dynamically at `http://127.0.0.1:6006`.
* **Programmatic Scorecard:** View automated decimal point precision output summaries calculated directly inside your terminal panel at the end of every run.
