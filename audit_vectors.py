import os
from dotenv import load_dotenv
from pinecone import Pinecone

# Load environmental variables from your local .env file
load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("INDEX_NAME", "workday-agentic-rag")

if not PINECONE_API_KEY:
    print("❌ Error: PINECONE_API_KEY is missing from your environment variables.")
    exit(1)

# Connect to Pinecone
pc = Pinecone(api_key=PINECONE_API_KEY)
index = pc.Index(INDEX_NAME)

print(f"📊 Connecting to Pinecone Index: '{INDEX_NAME}'...")

# 1. Fetch Global Index Statistics
stats = index.describe_index_stats()
total_vector_count = stats['total_vector_count']

print(f"\n==========================================")
print(f"       PINECONE VECTOR DATABASE REPORT    ")
print(f"==========================================")
print(f"✅ Status: Connected")
print(f"📈 Total Semantic Chunks Indexed: {total_vector_count}")

# 2. Query specific dummy/blank vectors to inspect metadata sources
# In a serverless setup, we query an empty vector to pull a list of metadata entries
if total_vector_count > 0:
    print(f"\n🔍 Scanning and extracting source document files from metadata...")
    
    # We send a dummy vector of 384 zeros to match all-MiniLM-L6-v2's dimensions
    dummy_vector = [0.0] * 384
    
    query_response = index.query(
        vector=dummy_vector,
        top_k=min(100, total_vector_count), # Pull max 100 entries to audit filenames
        include_metadata=True
    )
    
    # Extract unique source file names from vector metadata
    unique_sources = {}
    for match in query_response['matches']:
        metadata = match.get('metadata', {})
        source_file = metadata.get('source', 'Unknown Source')
        
        # Keep track of how many chunks we find per file in this sample
        unique_sources[source_file] = unique_sources.get(source_file, 0) + 1
        
    print(f"\n📁 Unique Document Files Currently Detected in your Database:")
    for file_path, samples_found in unique_sources.items():
        print(f"  • {file_path} (Verified and chunked into the index)")
        
    print(f"\n💡 Tip: If you see your filenames listed above, your Agentic RAG script can now read them.")
else:
    print("\n❌ The index is currently empty. Run 'python ingest.py' to upload your files first.")
print(f"==========================================\n")
