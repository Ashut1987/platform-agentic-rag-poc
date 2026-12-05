# Changes Made for Repository Review

This note summarizes the review-driven changes currently in the working tree.

## Configuration and startup

- Fixed the local OpenAI-compatible model URL default to
  `http://127.0.0.1:11435/v1`; model endpoint and model aliases are configurable
  through environment variables.
- Removed import-time Pinecone/model initialization and process exits from the
  application module. Missing Pinecone configuration now raises a configuration
  error when the application starts.
- Replaced the hard-coded ingestion directory with `DATA_DIR`, defaulting to
  `./data_source`.
- Added `.env.example` with placeholder configuration.

## Ingestion and retrieval

- Replaced randomized Python `hash()` vector IDs with deterministic SHA-256 IDs
  incorporating document identity, content version, chunk index, and chunk text.
- Added document title, type, version, source, and chunk metadata. Identical
  extracted document contents are indexed once.
- Ingestion replaces the configured Pinecone namespace before loading the current
  corpus. Use a namespace dedicated to this application because existing vectors
  in that namespace are deleted.
- Retrieval requests up to eight candidates, reranks by vector similarity and
  query-term overlap, and passes up to five chunks to generation.
- Added optional document-type and exact-source filters. Responses preserve chunk
  IDs and include source citations.

## Graph and API behavior

- Replaced the repeated-routing retry with a rewrite node that receives the failed
  draft, retrieved context, and critic feedback.
- Replaced the yes/no critic with a structured JSON verdict covering groundedness,
  relevance, insufficient evidence, and unsupported claims. Invalid verdicts fail
  closed; exhausted retries return an insufficient-evidence response.
- Added query validation (blank queries rejected; maximum length 4,000 characters),
  total request timeout, stable public API errors, configurable CORS, and `/health`
  and `/ready` endpoints.
- The API now invokes the async graph directly instead of creating a private event
  loop for each request.

## UI, dependencies, and documentation

- Made the Streamlit API endpoint configurable through `API_URL`, improved loading
  and error messages, and display citations when present.
- Added bounded dependency version ranges, including FastAPI, Uvicorn, HTTPX,
  Streamlit, and `langchain-openai`.
- Removed the unused and nonfunctional in-request RAGAS runner and its runtime
  dependencies. A separate batch evaluation workflow has not been added.
- Updated the README and technical documentation to describe `llama-server`, the
  actual configuration, setup, ingestion behavior, and current evaluation status.
- Added ignore patterns for local data, exports, databases, and environment files.

## Tests and checks

Added focused tests for structured critic parsing and routing, deterministic chunk
IDs, duplicate-content ingestion, and query validation.

Checks run successfully:

- `python -m unittest discover -s tests -v` (using the project virtual environment)
- `python -m py_compile app.py api.py ingest.py ui.py`
- `python -m pip check`
- LangGraph compilation smoke check
- `git diff --check`

## Items not changed or not yet implemented

- Existing files under `data_source/` are already tracked by Git. The new ignore
  rule does not remove them from the repository or its history; review and remove
  them deliberately before publishing if appropriate.
- Distinct-content resume variants are retained. Curate `DATA_DIR` or use the
  exact-source API filter to avoid mixing tailored versions.
- No license was selected or added.
- Pre-commit secret/large-file checks, CI workflows, Docker Compose, and a
  deterministic batch evaluation dataset/command remain future work.
- Pinecone and local model integration were not exercised against live services
  during these checks.
