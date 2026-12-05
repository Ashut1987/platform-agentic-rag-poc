import hashlib
import os
from pathlib import Path
from typing import Iterable, List

import docx2txt
import pypdf
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone, ServerlessSpec

load_dotenv()


class ConfigurationError(RuntimeError):
    pass


def _read_document(path: Path, data_dir: Path) -> Document:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        content = path.read_text(encoding="utf-8", errors="ignore")
    elif suffix == ".pdf":
        reader = pypdf.PdfReader(str(path))
        content = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif suffix == ".docx":
        content = docx2txt.process(str(path))
    else:
        raise ValueError(f"Unsupported document type: {suffix}")

    relative_source = path.relative_to(data_dir).as_posix()
    return Document(
        page_content=content,
        metadata={
            "source": relative_source,
            "title": path.stem,
            "document_type": suffix.lstrip("."),
            "date": "",
            "section": "",
            "doc_id": hashlib.sha256(relative_source.encode("utf-8")).hexdigest(),
            "doc_version": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        },
    )


def load_documents(data_dir: Path) -> List[Document]:
    supported_extensions = {".txt", ".pdf", ".docx"}
    documents = []
    seen_versions = set()
    for path in sorted(data_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in supported_extensions:
            document = _read_document(path, data_dir)
            version = document.metadata["doc_version"]
            if version not in seen_versions:
                documents.append(document)
                seen_versions.add(version)
    return documents


def _vector_id(doc_id: str, doc_version: str, chunk_index: int, content: str) -> str:
    identity = f"{doc_id}:{doc_version}:{chunk_index}:{content}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def _make_vectors(
    chunks: Iterable[Document], embeddings: HuggingFaceEmbeddings
) -> List[dict]:
    vectors = []
    for chunk_index, doc in enumerate(chunks):
        metadata = doc.metadata
        content = doc.page_content
        vectors.append(
            {
                "id": _vector_id(
                    metadata["doc_id"],
                    metadata["doc_version"],
                    chunk_index,
                    content,
                ),
                "values": embeddings.embed_query(content),
                "metadata": {
                    "source": metadata["source"],
                    "title": metadata["title"],
                    "document_type": metadata["document_type"],
                    "date": metadata["date"],
                    "section": metadata["section"],
                    "doc_id": metadata["doc_id"],
                    "doc_version": metadata["doc_version"],
                    "chunk_index": chunk_index,
                    "content": content,
                },
            }
        )
    return vectors


def ingest() -> int:
    pinecone_api_key = os.getenv("PINECONE_API_KEY")
    if not pinecone_api_key:
        raise ConfigurationError("PINECONE_API_KEY must be configured.")

    data_dir = Path(os.getenv("DATA_DIR", "./data_source")).expanduser().resolve()
    if not data_dir.is_dir():
        raise ConfigurationError(f"DATA_DIR is not an existing directory: {data_dir}")

    index_name = os.getenv("INDEX_NAME", "agentic-rag-poc")
    namespace = os.getenv("PINECONE_NAMESPACE", "portfolio-documents")
    documents = load_documents(data_dir)
    if not documents:
        raise ConfigurationError(f"No supported documents found in DATA_DIR: {data_dir}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, chunk_overlap=200, length_function=len
    )
    chunks = splitter.split_documents(documents)
    embeddings = HuggingFaceEmbeddings(
        model_name=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    )
    vectors = _make_vectors(chunks, embeddings)

    pinecone = Pinecone(api_key=pinecone_api_key)
    if index_name not in pinecone.list_indexes().names():
        pinecone.create_index(
            name=index_name,
            dimension=384,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region=os.getenv("PINECONE_REGION", "us-east-1")),
        )
    index = pinecone.Index(index_name)

    # This namespace is owned by ingestion; replace its vectors with this corpus.
    index.delete(delete_all=True, namespace=namespace)
    for start in range(0, len(vectors), 100):
        index.upsert(vectors=vectors[start : start + 100], namespace=namespace)
    return len(vectors)


if __name__ == "__main__":
    count = ingest()
    print(f"Ingested {count} chunks into the configured Pinecone namespace.")
