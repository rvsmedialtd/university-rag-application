import streamlit as st
import os
import shutil
from pathlib import Path
import tempfile
from datetime import datetime

# Import our existing functions
from create_database import generate_data_store, load_documents
from query_data import main as query_main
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

def init_app():
    """Initialize the Streamlit app"""
    st.set_page_config(
        page_title="RAG Document Assistant", 
        page_icon="🤖",
        layout="wide"
    )
    
    # Create upload directory if it doesn't exist
    os.makedirs(UPLOAD_PATH, exist_ok=True)

def get_database_stats():
    """Get statistics about the current database"""
    try:
        if not os.path.exists(CHROMA_PATH):
            return {"status": "No database found", "documents": 0, "chunks": 0}
        
        embedding_function = OpenAIEmbeddings()
        db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)
        
        # Get collection info
        collection = db._collection
        count = collection.count()
        
        return {
            "status": "Database ready", 
            "chunks": count,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    except Exception as e:
        return {"status": f"Error: {str(e)}", "chunks": 0}

def query_documents(question: str):
    """Query the document database"""
    try:
        # Prepare the DB
        embedding_function = OpenAIEmbeddings()
        db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)
        
        # Search the DB
        results = db.similarity_search_with_relevance_scores(question, k=3)
        
        if len(results) == 0 or results[0][1] < 0.7:
            return {
                "answer": "I couldn't find relevant information to answer your question.",
                "sources": [],
                "context": "No relevant context found."
            }
        
        context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
        prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
        prompt = prompt_template.format(context=context_text, question=question)
        
        model = ChatOpenAI()
        response_text = model.invoke(prompt).content
        
        sources = [doc.metadata.get("source", None) for doc, _score in results]
        
        return {
            "answer": response_text,
            "sources": sources,
            "context": context_text
        }
    except Exception as e:
        return {
            "answer": f"Error querying documents: {str(e)}",
            "sources": [],
            "context": ""
        }

def save_uploaded_file(uploaded_file):
    """Save uploaded file to the data directory"""
    try:
        # Determine the appropriate subdirectory based on file type
        file_extension = uploaded_file.name.split('.')[-1].lower()
        
        if file_extension == 'pdf':
            save_path = os.path.join(DATA_PATH, "pdfs")
        elif file_extension in ['md', 'markdown']:
            save_path = os.path.join(DATA_PATH, "articles")
        elif file_extension == 'txt':
            save_path = os.path.join(DATA_PATH, "manuals")
        else:
            save_path = UPLOAD_PATH
        
        # Create directory if it doesn't exist
        os.makedirs(save_path, exist_ok=True)
        
        # Save the file
        file_path = os.path.join(save_path, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        return file_path
    except Exception as e:
        st.error(f"Error saving file: {str(e)}")
        return None

def rebuild_database():
    """Rebuild the database with all documents"""
    try:
        with st.spinner("Rebuilding database... This may take a few minutes."):
            generate_data_store()
        st.success("Database rebuilt successfully!")
        st.rerun()
    except Exception as e:
        st.error(f"Error rebuilding database: {str(e)}")

def main():
    init_app()
    
    # Sidebar
    with st.sidebar:
        st.title("🤖 RAG Assistant")
        st.markdown("---")
        
        # Database Status
        st.subheader("📊 Database Status")
        stats = get_database_stats()
        st.metric("Status", stats["status"])
        st.metric("Total Chunks", stats["chunks"])
        if "last_updated" in stats:
            st.caption(f"Last updated: {stats['last_updated']}")
        
        st.markdown("---")
        
        # Database Management
        st.subheader("🔧 Database Management")
        if st.button("🔄 Rebuild Database", type="primary"):
            rebuild_database()
        
        if st.button("🗑️ Clear Database"):
            if os.path.exists(CHROMA_PATH):
                shutil.rmtree(CHROMA_PATH)
                st.success("Database cleared!")
                st.rerun()
        
        st.markdown("---")
        st.caption("Upload documents and ask questions about their content using OpenAI's GPT models.")
    
    # Main content
    st.title("📚 Document Q&A Assistant")
    st.markdown("Upload documents and ask questions about their content!")
    
    # Create two columns
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📁 Upload Documents")
        
        # File uploader
        uploaded_files = st.file_uploader(
            "Choose files to upload",
            type=['pdf', 'txt', 'md'],
            accept_multiple_files=True,
            help="Supported formats: PDF, TXT, MD (Markdown)"
        )
        
        if uploaded_files:
            st.write("Files to upload:")
            for file in uploaded_files:
                st.write(f"- {file.name} ({file.size} bytes)")
            
            if st.button("📤 Upload Files"):
                uploaded_count = 0
                for uploaded_file in uploaded_files:
                    file_path = save_uploaded_file(uploaded_file)
                    if file_path:
                        uploaded_count += 1
                        st.success(f"✅ {uploaded_file.name} uploaded successfully!")
                
                if uploaded_count > 0:
                    st.info("💡 Remember to rebuild the database to include new files in your searches.")
        
        # Show current documents
        st.subheader("📋 Current Documents")
        if os.path.exists(DATA_PATH):
            for root, dirs, files in os.walk(DATA_PATH):
                if files:
                    relative_path = os.path.relpath(root, DATA_PATH)
                    if relative_path != ".":
                        st.write(f"**{relative_path}/**")
                    for file in files:
                        if file.endswith(('.pdf', '.txt', '.md')):
                            file_size = os.path.getsize(os.path.join(root, file))
                            st.write(f"  - {file} ({file_size:,} bytes)")
    
    with col2:
        st.subheader("💬 Ask Questions")
        
        # Question input
        question = st.text_area(
            "What would you like to know?",
            height=100,
            placeholder="Ask any question about your documents..."
        )
        
        if st.button("🔍 Search Documents", type="primary"):
            if not question.strip():
                st.warning("Please enter a question!")
            elif stats["chunks"] == 0:
                st.warning("No documents in database! Upload some documents and rebuild the database first.")
            else:
                with st.spinner("Searching documents..."):
                    result = query_documents(question)
                
                # Display answer
                st.subheader("💡 Answer")
                st.write(result["answer"])
                
                # Display sources
                if result["sources"]:
                    st.subheader("📖 Sources")
                    for i, source in enumerate(set(result["sources"]), 1):
                        if source:
                            st.write(f"{i}. {source}")
                
                # Display context (expandable)
                if result["context"]:
                    with st.expander("🔍 View Context Used"):
                        st.text_area("Context", result["context"], height=200)
    
    # Example questions
    st.markdown("---")
    st.subheader("💡 Example Questions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📚 About Alice in Wonderland"):
            st.session_state.example_question = "How does Alice meet the Mad Hatter?"
    
    with col2:
        if st.button("🏢 About Enterprise AI"):
            st.session_state.example_question = "What are the key concepts in enterprise AI?"
    
    with col3:
        if st.button("🌿 About Ayurveda"):
            st.session_state.example_question = "What are the principles of Ayurveda?"
    
    # Handle example questions
    if hasattr(st.session_state, 'example_question'):
        question = st.session_state.example_question
        if stats["chunks"] > 0:
            with st.spinner("Searching documents..."):
                result = query_documents(question)
            
            st.subheader(f"💡 Answer to: {question}")
            st.write(result["answer"])
            
            if result["sources"]:
                st.subheader("📖 Sources")
                for i, source in enumerate(set(result["sources"]), 1):
                    if source:
                        st.write(f"{i}. {source}")
        else:
            st.warning("No documents in database! Upload some documents and rebuild the database first.")
        
        # Clear the example question
        del st.session_state.example_question

if __name__ == "__main__":
    main()