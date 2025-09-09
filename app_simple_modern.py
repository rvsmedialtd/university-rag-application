import streamlit as st
import os
import shutil
from datetime import datetime

# Import our existing functions
from create_database import generate_data_store, load_documents
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Constants
CHROMA_PATH = "chroma"
DATA_PATH = "data"
UPLOAD_PATH = "data/uploads"

PROMPT_TEMPLATE = """
Answer the question based only on the following context:

{context}

---

Answer the question based on the above context: {question}
"""

def get_database_stats():
    """Get statistics about the current database"""
    try:
        if not os.path.exists(CHROMA_PATH):
            return {"status": "No database", "chunks": 0, "documents": 0}
        
        embedding_function = OpenAIEmbeddings()
        db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)
        collection = db._collection
        count = collection.count()
        
        # Count documents
        doc_count = 0
        for root, dirs, files in os.walk(DATA_PATH):
            doc_count += len([f for f in files if f.endswith(('.pdf', '.txt', '.md'))])
        
        return {
            "status": "Ready",
            "chunks": count,
            "documents": doc_count
        }
    except Exception as e:
        return {"status": "Error", "chunks": 0, "documents": 0}

def query_documents(question: str):
    """Query the document database"""
    try:
        embedding_function = OpenAIEmbeddings()
        db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)
        
        results = db.similarity_search_with_relevance_scores(question, k=3)
        
        if len(results) == 0 or results[0][1] < 0.7:
            return {
                "answer": "I couldn't find relevant information to answer your question. Try uploading more documents or rephrasing your question.",
                "sources": []
            }
        
        context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
        prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
        prompt = prompt_template.format(context=context_text, question=question)
        
        model = ChatOpenAI()
        response_text = model.invoke(prompt).content
        
        sources = list(set([doc.metadata.get("source", "") for doc, _score in results if doc.metadata.get("source")]))
        
        return {
            "answer": response_text,
            "sources": sources
        }
    except Exception as e:
        return {
            "answer": f"Error: {str(e)}",
            "sources": []
        }

def save_uploaded_file(uploaded_file):
    """Save uploaded file to the data directory"""
    try:
        file_extension = uploaded_file.name.split('.')[-1].lower()
        
        if file_extension == 'pdf':
            save_path = os.path.join(DATA_PATH, "pdfs")
        elif file_extension in ['md', 'markdown']:
            save_path = os.path.join(DATA_PATH, "articles")
        elif file_extension == 'txt':
            save_path = os.path.join(DATA_PATH, "manuals")
        else:
            save_path = UPLOAD_PATH
        
        os.makedirs(save_path, exist_ok=True)
        file_path = os.path.join(save_path, uploaded_file.name)
        
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        return file_path
    except Exception as e:
        return None

def main():
    st.set_page_config(
        page_title="Modern RAG Assistant",
        page_icon="🤖",
        layout="wide"
    )
    
    # Initialize session state
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'input_key' not in st.session_state:
        st.session_state.input_key = 0
    
    # Apply dark theme CSS
    st.markdown("""
    <style>
    .main {
        background-color: #0e1117;
        color: #fafafa;
    }
    .stButton > button {
        background-color: #262730;
        color: #fafafa;
        border: 1px solid #4a4a4a;
    }
    .stTextInput > div > div > input {
        background-color: #262730;
        color: #fafafa;
        border: 1px solid #4a4a4a;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.title("🤖 Modern Document Assistant")
    st.markdown("Upload documents and ask questions to get intelligent answers")
    
    # Get stats
    stats = get_database_stats()
    
    # Layout: Sidebar (30%) + Main (70%)
    col1, col2 = st.columns([0.3, 0.7])
    
    # Left column: Database management
    with col1:
        st.subheader("📊 Database Status")
        
        # Display stats
        st.metric("Status", stats["status"])
        st.metric("Documents", stats["documents"])
        st.metric("Text Chunks", stats["chunks"])
        
        st.markdown("---")
        
        # Database controls
        st.subheader("🔧 Management")
        
        if st.button("🔄 Rebuild Database", use_container_width=True):
            with st.spinner("Rebuilding database..."):
                try:
                    generate_data_store()
                    st.success("✅ Database rebuilt successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
        
        if st.button("🗑️ Clear Database", use_container_width=True):
            if os.path.exists(CHROMA_PATH):
                shutil.rmtree(CHROMA_PATH)
                st.success("✅ Database cleared!")
                st.rerun()
        
        st.markdown("---")
        
        # File upload
        st.subheader("📁 Upload Files")
        uploaded_files = st.file_uploader(
            "Choose files",
            type=['pdf', 'txt', 'md'],
            accept_multiple_files=True,
            help="Upload PDF, TXT, or Markdown files"
        )
        
        if uploaded_files and st.button("📤 Upload Files", use_container_width=True):
            uploaded_count = 0
            for uploaded_file in uploaded_files:
                file_path = save_uploaded_file(uploaded_file)
                if file_path:
                    uploaded_count += 1
            
            st.success(f"✅ Uploaded {uploaded_count} files!")
            st.info("💡 Remember to rebuild the database!")
        
        st.markdown("---")
        
        # Current files
        st.subheader("📋 Current Files")
        if os.path.exists(DATA_PATH):
            file_count = 0
            for root, dirs, files in os.walk(DATA_PATH):
                for file in files:
                    if file.endswith(('.pdf', '.txt', '.md')):
                        file_count += 1
                        file_type = file.split('.')[-1].upper()
                        st.text(f"{file_type}: {file[:20]}...")
            
            if file_count == 0:
                st.info("No files uploaded")
        else:
            st.info("No files uploaded")
    
    # Right column: Chat interface
    with col2:
        st.subheader("💬 Chat with Your Documents")
        
        # Display chat messages
        for message in st.session_state.messages:
            if message["role"] == "user":
                with st.chat_message("user"):
                    st.write(message["content"])
            else:
                with st.chat_message("assistant"):
                    st.write(message["content"])
                    if message.get("sources"):
                        st.caption("Sources: " + ", ".join([os.path.basename(s) for s in message["sources"]]))
        
        # Chat input
        user_question = st.chat_input("Ask a question about your documents...")
        
        # Handle user input
        if user_question:
            # Add user message
            st.session_state.messages.append({"role": "user", "content": user_question})
            
            # Get response
            if stats["chunks"] == 0:
                response = {
                    "answer": "No documents in database. Please upload some documents and rebuild the database first.",
                    "sources": []
                }
            else:
                with st.spinner("Thinking..."):
                    response = query_documents(user_question)
            
            # Add assistant message
            st.session_state.messages.append({
                "role": "assistant", 
                "content": response["answer"],
                "sources": response["sources"]
            })
            
            st.rerun()
        
        # Example questions (only show if no messages)
        if len(st.session_state.messages) == 0:
            st.markdown("### 💡 Try asking:")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("📚 About Alice", use_container_width=True):
                    question = "How does Alice meet the Mad Hatter?"
                    st.session_state.messages.append({"role": "user", "content": question})
                    if stats["chunks"] > 0:
                        response = query_documents(question)
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": response["answer"],
                            "sources": response["sources"]
                        })
                    st.rerun()
            
            with col2:
                if st.button("🏢 Enterprise AI", use_container_width=True):
                    question = "What are the key concepts in enterprise AI?"
                    st.session_state.messages.append({"role": "user", "content": question})
                    if stats["chunks"] > 0:
                        response = query_documents(question)
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": response["answer"],
                            "sources": response["sources"]
                        })
                    st.rerun()
            
            with col3:
                if st.button("🌿 Ayurveda", use_container_width=True):
                    question = "What are the principles of Ayurveda?"
                    st.session_state.messages.append({"role": "user", "content": question})
                    if stats["chunks"] > 0:
                        response = query_documents(question)
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": response["answer"],
                            "sources": response["sources"]
                        })
                    st.rerun()

if __name__ == "__main__":
    main()