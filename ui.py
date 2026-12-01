import streamlit as st
import httpx

st.set_page_config(
    page_title="Agentic RAG Portfolio Workspace Dashboard",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Ashutosh Tiwari Profile - Agentic RAG Assistant")
st.subheader("Query your verified resume portfolio databank with real-time Self-RAG factual correction loops.")

# Set target backend API coordinator mapping link
API_URL = "http://localhost:8000/api/v1/query"

# Initialize interactive chat session variables memory
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Display interactive historically processed panels
for chat in st.session_state.chat_history:
    with st.chat_message(chat["role"]):
        st.write(chat["text"])

# Target prompt workspace text collection bar
user_prompt = st.chat_input("Ask anything about Ashutosh's cloud architecture expertise, metrics, or certifications...")

if user_prompt:
    # 1. Print human message entry immediately to the screen
    st.session_state.chat_history.append({"role": "user", "text": user_prompt})
    with st.chat_message("user"):
        st.write(user_prompt)
        
    # 2. Open an active loader spinner container while talking to the API layer
      # 2. Open an active loader spinner container while talking to the API layer
        # 2. Open an active loader spinner container while talking to the API layer
    with st.chat_message("assistant"):
        with st.spinner("Brain calculating... Searching Pinecone indices & fact-checking hallucination boundaries..."):
            try:
                # CORRECTION: Changed parameter argument 'proxies' to 'proxy=None' 
                # This explicitly forces modern HTTPX libraries to bypass network lookup routing rules.
                with httpx.Client(trust_env=False, proxy=None) as client:
                    response = client.post(
                        API_URL, 
                        json={"query": user_prompt}, 
                        timeout=180.0
                    )
                
                if response.status_code == 200:
                    payload = response.json()
                    answer_text = payload.get("generation", "No text generated.")
                    
                    st.write(answer_text)
                    st.session_state.chat_history.append({"role": "assistant", "text": answer_text})
                    
                    # Optional sidebar details panel detailing tracking structures
                    with st.sidebar:
                        st.write("### Latest Request Graph Metrics Summary")
                        st.write(f"**Decomposed Queries:** {payload.get('sub_queries')}")
                        st.write(f"**Total Pinecone Chunks Fetched:** {len(payload.get('retrieved_documents', []))}")
                else:
                    error_msg = f"⚠️ Backend error code received: {response.status_code}. Technical breakdown: {response.text}"
                    st.error(error_msg)
            except Exception as e:
                st.error(f"❌ Connection to FastAPI server gateway refused: {str(e)}")
