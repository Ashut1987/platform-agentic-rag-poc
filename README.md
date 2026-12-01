# Production-Grade Decoupled Agentic RAG System

An enterprise-grade, resource-optimized **Agentic RAG (Retrieval-Augmented Generation)** portfolio assistant. This system features an asynchronous state graph orchestration loop built on **LangGraph**, live indexing against a cloud **Pinecone Index**, a localized adversarial fact-checking gate (**Self-RAG**), and a completely decoupled front-end architecture.

---

## 🏗️ Architectural Topology Diagram

```text
       +-------------------------------------------------+

       |         USER WEB INTERFACE (ui.py)             |
       |  Streamlit Chat Application Dashboard UI [8501] |
       +-----------------------┬-------------------------+
                               │
                               │ Asynchronous HTTP REST (Proxy Bypass)
                               ▼
       +-------------------------------------------------+

       |         API SERVER GATEWAY (api.py)             |
       |  FastAPI Router / Dedicated OS Worker Thread     |
       +-----------------------┬-------------------------+
                               │
                               │ Thread-Isolated Invoke State
                               ▼
       +-------------------------------------------------+

       |       CORE STATE MACHINE CORE (app.py)          |
       |  LangGraph Cyclic Orchestrator Workflow         |
       +------------------┬─────────────────┬------------+
                          │                 │
     Live Vector Queries  │                 │ Local Sockets (Port 11435)
                          ▼                 ▼
   ┌───────────────────────────┐     ┌───────────────────────────┐
   │  PINECONE CLOUD DATABASE  │     │   LOCAL EVALUATOR CRITIC  │
   │ Serverless Context Index  │     │   llama-server / Qwen 0.5B│
   └───────────────────────────┘     └───────────────────────────┘
```

---

## ⚡ Key Architectural Optimizations (Low-Compute Update)

1. **Decoupled API & User Interface Layer:** Separates user interactions from heavy model execution frameworks, resolving Windows async thread locks.
2. **GPU-Free Native CPU Execution:** Configures local compute instances via `llama-server.exe` to run strictly inside system memory using `--device none`, completely wiping out local graphics hardware `OutOfDeviceMemory` allocation crashes.
3. **Adversarial Fact-Check Quality Gate (Self-RAG):** Integrates an active local micro-critic (`Qwen2.5`) to validate synthesis responses on the fly, systematically eliminating hallucinations.
4. **Context Throttling & Direct IP Bindings:** Restricts retrieval limits dynamically to optimize CPU processing footprints, allowing synthesis loops to resolve in under 5 seconds.

---

## 🛠️ Environment Workspace Initialization

### 1. Model Matrix Requirements
To keep your laptop's memory footprint light, download and run the micro evaluator critic model. Ensure it is configured with low-thread constraints inside its own standalone PowerShell background terminal:

```powershell
cd C:\Users\ashut\platform-agentic-rag-poc

# Run the localized validation gate on Port 11435 using system RAM
llama-server --model ./models/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf --port 11435 --ctx-size 2048 --gpu-layers 0 --threads 2 --device none
```

### 2. Synchronization of Project Files
Initialize your virtual environment, update pip tracking files, and synchronize your package dependencies:
```bash
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\activate

pip install fastapi uvicorn streamlit httpx pinecone-client langchain-core langchain-openai langchain-ollama python-dotenv datasets ragas
```

### 3. File System Parameter Specifications (`.env`)
Create an explicit environment configuration block inside a file named exactly `.env` in your root folder:
```env
PINECONE_API_KEY=your_secret_pinecone_cloud_key_here
INDEX_NAME=agentic-rag-poc
DATA_DIR=data_source
HF_TOKEN=your_upgraded_hf_write_token_here
```

---

## 🚀 Runtime Execution Matrix

To run the complete production workspace layout, launch these processes across separate terminal windows:

* **Terminal Window 1: The Core Backend API Server Gateway**
  ```bash
  .\venv\Scripts\activate
  python api.py
  ```
  *Hosts the worker-thread isolated endpoint at `http://127.0.0.1:8000` (Swagger docs live at `/docs`).*

* **Terminal Window 2: The Visual Chat Application Interface**
  ```bash
  .\venv\Scripts\activate
  streamlit run ui.py
  ```
  *Spins up your user dashboard application window natively on Port `8501`.*

---

## ⚠️ Git Configuration Rules (`.gitignore`)
This repository enforces strict size parameters. Heavy models and hidden machine tracing caches are systematically ignored before pushes to the cloud repository branch:
```text
venv/
__pycache__/
models/
*.gguf
.env
.phoenix/
phoenix.db
```
