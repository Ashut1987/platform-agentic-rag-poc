# Current POC vs. Suggested Target

This document compares the repository as it exists on the review branch with the
proposed direction. The **Suggested target** column is guidance, not a claim that
the feature has already been implemented.

| Area | Current POC | Suggested target |
|---|---|---|
| Product shape | A Streamlit chat UI calls one FastAPI query endpoint. | An API-first task service; chat is one client, alongside programmatic callers and future UIs. |
| API contract | `POST /api/v1/query` accepts a question and optional document-type/source filters. It returns an answer, retrieved text, and citations. | Versioned, typed task requests such as `retrieve_answer`, `extract`, `compare`, `classify`, and `generate_report`; validated result schemas and selectable output formats. |
| Orchestration | A fixed LangGraph: route → retrieve → rerank → generate → critic → rewrite or reject. It allows one rewrite by default. | A master workflow selects among registered, bounded sub-workflows. Add capabilities through a tested registry rather than unconstrained agent creation. |
| Function vs. LLM | The graph uses the LLM for generation, rewriting, and criticism. Some ingestion and API behavior is ordinary Python, but there is no general task-routing policy. | Declare each operation as function-only, LLM-only, or hybrid. Use Python for exact calculations, validation, parsing, and rendering; use LLMs for language and semantic reasoning. Route clear requests by rules, and ask a constrained classifier or user when ambiguous. |
| Pinecone | Pinecone is the active vector database. The POC stores chunk text in metadata as well as embeddings, and has stable chunk IDs, version metadata, filtering, and retrieval. | Keep Pinecone in the POC to learn indexing, namespaces, metadata filters, retrieval, deletion, and performance. Put database calls behind a small adapter so production can retain Pinecone or change stores without rewriting workflows. |
| Ingestion and versions | Ingestion replaces all vectors in its configured namespace. Identical extracted contents are deduplicated; distinct-content document variants remain. | Use a staging/versioned ingestion flow and switch the active corpus only after successful validation. Define a reviewed policy for conflicting document versions. Never share the ingestion namespace with unrelated data. |
| Retrieval quality | Fetches up to eight candidates, reranks by vector score plus query-term overlap, and gives up to five chunks to generation. | Evaluate hybrid retrieval, filters, and optional rerankers against known evidence. Track Recall@k/MRR or nDCG using expected source/chunk IDs before adding more complexity. |
| Answer quality | A structured critic checks groundedness, relevance, insufficient evidence, and unsupported claims. A failed check can trigger one rewrite; exhausted checks return an abstention. | Keep request-time checks bounded. Test citations, abstentions, and failure cases with a labeled dataset; use human review for uncertain or conflicting evidence. |
| Human-in-the-loop | No persistent review/pause/resume flow is implemented. | Add workflow checkpoints and approval interrupts. Pause when policy requires review, persist the decision, and resume the same task after approval or correction. |
| Models and laptop resources | Configurable local OpenAI-compatible `llama-server`; generator and critic default to one local model alias. The graph does not create multiple independent agent models. | On a 16 GB CPU-oriented laptop, keep one quantized model loaded and calls sequential. Add capabilities as workflows sharing that model, not as concurrently loaded models. Benchmark latency and memory before increasing model size or context. |
| Outputs | JSON API response with text, retrieved chunks, and source/chunk citations; the UI presents chat text and citations. | Keep JSON as the base contract; add deterministic renderers for Markdown, CSV, or PDF only for task types that need them. Return task status, warnings, sources, and artifact references consistently. |
| Long-running work | Requests run through the async graph with a total timeout. There is no durable job queue, job-status endpoint, or persisted workflow state. | For long tasks, submit a job and return an ID; provide status, result, and cancellation endpoints. Use durable state, idempotency, bounded retries, and a queue when production load requires it. |
| Privacy and access control | Pinecone is cloud-hosted and receives chunk text metadata. The repository has personal source files already tracked; `.gitignore` does not remove tracked files or history. API authentication/authorization is not implemented. | Use synthetic/non-sensitive content while learning. Before real use, decide where data may be stored, address tracked documents/history deliberately, add authentication/authorization and tenant isolation, and document retention/deletion. |
| Observability | Health/readiness endpoints and limited application logging are present. No tracing or evaluation dashboard is configured. | Add OpenTelemetry-compatible traces for task IDs, workflow versions, node timings, retries, model usage, retrieval IDs, and outcomes. Avoid logging full prompts or private document content. |
| Evaluation | Six focused unit tests cover critic parsing/routing, stable IDs, duplicate-content handling, and query validation. Live Pinecone/model integration tests and a benchmark dataset are absent. The old in-request RAGAS runner was removed. | Add a deterministic question/evidence fixture, mocked component tests, workflow tests, API tests, and CI. Optionally add an offline evaluator such as DeepEval or RAGAS; compare judge results with human-reviewed examples. |
| Fine-tuning | No fine-tuning workflow is implemented. | First improve retrieval, prompts, and evaluation. Consider LoRA later only for a measured style/task gap; use an appropriate GPU environment and reviewed, permitted training data. RAG remains the mechanism for changing knowledge. |
| Production operations | Local POC setup; no production deployment pipeline, queue, or infrastructure-as-code is included. | Add staged environments, managed secrets, health checks, resource limits, backups, auditability, CI/security scans, and deployment automation. Choose managed or self-hosted model/vector services based on data policy and operating cost. |

## Suggested implementation order

1. Define three concrete task contracts and expected outputs: retrieval answer,
   structured extraction, and document comparison.
2. Implement a small workflow registry with function/LLM/hybrid execution declared
   for each step; test that function-only tasks do not call the model.
3. Keep using Pinecone in the POC, but make ingestion versioned and safe to replace.
   Measure retrieval against expected source/chunk IDs.
4. Add persistent task state, human-review interrupts, and tracing.
5. Add authentication, tenant/data boundaries, CI, and production deployment
   controls before exposing the service to production users.

## Repository references

- [API contract and lifecycle](./api.py)
- [LangGraph orchestration and Pinecone retrieval](./app.py)
- [Document ingestion and namespace replacement](./ingest.py)
- [Current setup and known limitations](./README.md)
- [Review-driven changes and validation](./CHANGES_REVIEW.md)
