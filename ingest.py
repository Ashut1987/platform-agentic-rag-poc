import os
import sys
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
import pypdf
import docx2txt
from langchain_core.documents import Document

# ==========================================
# 1. ENVIRONMENT & SECURITY VALIDATION LAYER
# ==========================================
load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("INDEX_NAME", "agentic-rag-poc")
DATA_DIR = r"C:\Users\ashut\platform-agentic-rag-poc\data_source"

if not PINECONE_API_KEY:
    print("\n❌ CRITICAL ERROR: PINECONE_API_KEY variable is missing from your '.env' file.")
    sys.exit(1)

print("⚙️ Initializing secure local embedding model (all-MiniLM-L6-v2)...")
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

pc = Pinecone(api_key=PINECONE_API_KEY)

# Verify or create index
if INDEX_NAME not in pc.list_indexes().names():
    print(f"📦 Index '{INDEX_NAME}' not found. Creating a serverless instance...")
    pc.create_index(
        name=INDEX_NAME,
        dimension=384,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

index = pc.Index(INDEX_NAME)

# ==========================================
# 2. DYNAMIC MULTI-FORMAT FILE SCANNING
# ==========================================
if not os.path.exists(DATA_DIR):
    print(f"⚠️ Directory '{DATA_DIR}' does not exist.")
    sys.exit(1)

raw_documents = []
print(f"\n📁 Native OS scanning target folder: '{DATA_DIR}'...")

for root, dirs, files in os.walk(DATA_DIR):
    for file in files:
        full_file_path = os.path.join(root, file)
        ext = file.lower()
        
        try:
            if ext.endswith('.txt'):
                print(f"  Example text flag 📝 Parsing TXT File: {file}")
                with open(full_file_path, "r", encoding="utf-8", errors="ignore") as f:
                    raw_documents.append(Document(page_content=f.read(), metadata={"source": full_file_path}))
            elif ext.endswith('.pdf'):
                print(f"  Example pdf flag 📕 Parsing PDF File: {file}")
                reader = pypdf.PdfReader(full_file_path)
                pdf_text = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
                raw_documents.append(Document(page_content=pdf_text, metadata={"source": full_file_path}))
            elif ext.endswith('.docx'):
                print(f"  Example docx flag 📘 Parsing DOCX File: {file}")
                raw_documents.append(Document(page_content=docx2txt.process(full_file_path), metadata={"source": full_file_path}))
                
        except Exception as e:
            print(f"  ⚠️ Error parsing file {file}: {str(e)}")

print(f"\n📄 Scanning Completed. Total raw text segments successfully parsed: {len(raw_documents)}")
if len(raw_documents) == 0:
    print("⚠️ No valid documents were found to process. Pipeline stopped.")
    sys.exit(0)

# ==========================================
# 3. HIERARCHICAL TEXT SPLITTING (OPTION B)
# ==========================================
print("\n🧠 Executing Production-Grade Hierarchical Text Splitting...")
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,     # Max characters per chunk (approx. 150-200 words)
    chunk_overlap=200,   # Overlap buffer prevents splitting sentences or cutting vital context in half
    length_function=len
)

all_semantic_chunks = text_splitter.split_documents(raw_documents)
print(f"✂️ System split your assets into {len(all_semantic_chunks)} clean contextual fragments.")

# ==========================================
# 4. BATCH VECTOR EMBEDDING & PINECONE STORAGE
# ==========================================
print(f"🚀 Vectorizing chunks and executing batch upsert to Pinecone Index: '{INDEX_NAME}'...")

vectors_to_upsert = []
for idx, doc in enumerate(all_semantic_chunks):
    text_content = doc.page_content
    source_file = doc.metadata.get("source", "unknown_source")
    
    # Generate vector embeddings entirely locally on hardware
    chunk_embedding = embeddings.embed_query(text_content)
    
    # Use deterministic hash signatures to keep IDs completely unique per text block
    vectors_to_upsert.append({
        "id": f"doc_chunk_{idx}_{abs(hash(text_content)) % 100000}",
        "values": chunk_embedding,
        "metadata": {
            "source": doc.metadata.get("source", "unknown_source"),
            "content": text_content
        }
    })

# Batch upsert structures safely in blocks of 100
batch_size = 100
for i in range(0, len(vectors_to_upsert), batch_size):
    chunk_batch = vectors_to_upsert[i:i + batch_size]
    index.upsert(vectors=chunk_batch)

print(f"\n🎯 Success! Your {INDEX_NAME} index has been completely populated with all files.")
