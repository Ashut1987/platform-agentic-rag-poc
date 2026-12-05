# Local Agentic RAG POC

A small document-question-answering application using FastAPI, Streamlit, LangGraph,
Pinecone, local sentence-transformer embeddings, and an OpenAI-compatible local
`llama-server`. Pinecone stores the vectors and document chunks; the language model
endpoint is configured separately and defaults to loopback.

## Requirements

- Python 3.11 or 3.12
- A Pinecone index/API key
- `llama-server` with an OpenAI-compatible `/v1` endpoint
- A local model file (not included in this repository)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `PINECONE_API_KEY`. Set `DATA_DIR` to the directory containing
your documents; the default is `./data_source`. Model base URL, model aliases, API
URL, timeouts, namespace, and CORS origins can also be configured there.

Start a local model server. For example:

```powershell
llama-server --model .\models\Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf `
  --host 127.0.0.1 --port 11435 --alias local-model `
  --ctx-size 2048 --gpu-layers 0 --threads 2
```

The default API base URL is `http://127.0.0.1:11435/v1`. Set `GENERATOR_MODEL` and
`CRITIC_MODEL` to the model alias exposed by your server.

## Ingest documents

Put supported `.txt`, `.pdf`, and `.docx` files under `DATA_DIR`, then run:

```powershell
python ingest.py
```

Ingestion deterministically hashes document/chunk identities and replaces all
vectors in `PINECONE_NAMESPACE`. Use a namespace dedicated to this application:
the command deletes that namespace's existing vectors before loading the current
corpus. Identical extracted document contents are indexed once. Distinct content
versions remain separate; use the API's exact `source` filter or curate `DATA_DIR`
when you need to avoid mixing tailored versions. `data_source/` is
ignored for future additions, but files already tracked by Git remain in the
repository and its history; `.gitignore` does not remove them. Review privacy,
copyright, and employment terms before publishing or sharing the repository.

## Run the application

In separate terminals:

```powershell
python api.py
```

```powershell
streamlit run ui.py
```

The UI defaults to `http://127.0.0.1:8000/api/v1/query`; configure `API_URL` to use
another API host. FastAPI provides `/health`, `/ready`, and interactive API docs at
`/docs`. Readiness reports Pinecone and local model health.

## Retrieval behavior

The graph retrieves up to eight candidates per query, deduplicates by stable vector
ID, reranks by vector similarity and query-term overlap, and passes the top five
chunks to generation. Requests may optionally filter retrieval to `txt`, `pdf`, or
`docx` and/or an exact relative `source` path. A structured critic verdict checks
groundedness, relevance, insufficient evidence, and unsupported claims. On failure
it rewrites the search query once by default, using the draft and retrieved context;
exhausted or malformed verdicts produce a safe insufficient-evidence response.
Successful responses include source and chunk citations.

No RAGAS evaluation runs during chat requests. Evaluation, licensing, secret-scan
automation, Docker deployment, and removal of already-tracked personal documents
are not configured by this POC.
