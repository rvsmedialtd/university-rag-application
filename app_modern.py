import streamlit as st
import os
import shutil
import time
import json
from datetime import datetime

# Import our existing functions
from create_database import generate_data_store, load_documents, add_new_documents, rebuild_database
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
CHAT_HISTORY_PATH = "chat_history"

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
            "status": "🟢 Ready",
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
        
        # Use a more reasonable threshold (0.5 instead of 0.7)
        if len(results) == 0 or results[0][1] < 0.5:
            return {
                "answer": "I couldn't find relevant information to answer your question. Try uploading more documents or rephrasing your question.",
                "sources": []
            }
        
        context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
        prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
        prompt = prompt_template.format(context=context_text, question=question)
        
        model = ChatOpenAI(model="gpt-4o-mini")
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

def save_chat_history(chat_name: str, messages: list):
    """Save current chat to a JSON file"""
    try:
        os.makedirs(CHAT_HISTORY_PATH, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{chat_name}_{timestamp}.json"
        filepath = os.path.join(CHAT_HISTORY_PATH, filename)
        
        chat_data = {
            "name": chat_name,
            "timestamp": timestamp,
            "messages": messages
        }
        
        with open(filepath, 'w') as f:
            json.dump(chat_data, f, indent=2)
        
        return filepath
    except Exception as e:
        return None

def load_chat_history(filepath: str):
    """Load chat history from a JSON file"""
    try:
        with open(filepath, 'r') as f:
            chat_data = json.load(f)
        return chat_data["messages"]
    except Exception as e:
        return []

def get_saved_chats():
    """Get list of saved chat files"""
    try:
        if not os.path.exists(CHAT_HISTORY_PATH):
            return []
        
        chat_files = []
        for filename in os.listdir(CHAT_HISTORY_PATH):
            if filename.endswith('.json'):
                filepath = os.path.join(CHAT_HISTORY_PATH, filename)
                try:
                    with open(filepath, 'r') as f:
                        chat_data = json.load(f)
                    chat_files.append({
                        "name": chat_data.get("name", "Unnamed Chat"),
                        "timestamp": chat_data.get("timestamp", ""),
                        "filepath": filepath,
                        "message_count": len(chat_data.get("messages", []))
                    })
                except:
                    continue
        
        # Sort by timestamp (newest first)
        chat_files.sort(key=lambda x: x["timestamp"], reverse=True)
        return chat_files
    except Exception as e:
        return []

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
    .st-emotion-cache-r44huj h3 {font-size: 1rem;}
    .st-emotion-cache-p38tq{font-size: 1rem;}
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
    /* Left column styling */
    .stColumn:first-child {
        background-color: #f0f0f0;
        padding: 10px;
        border-radius: 5px;
    }
                .st-emotion-cache-zy6yx3{padding-left:0px; padding:2rem 1rem 10rem}
                .st-emotion-cache-1h9usn1{border-left:1px  border-right:1px ;}
                
    .stColumn:first-child{background-color: #ffffff; padding: 10px; border-radius: 5px;}
    </style>
    """, unsafe_allow_html=True)
    
    # Get stats
    stats = get_database_stats()
    
    # Layout: Sidebar (30%) + Main (70%)
    col1, col2 = st.columns([0.2, 0.8])
    
    # Left column: Database management
    with col1:
        # University Logo
        st.markdown("""
        <div style="display: flex; justify-content: flex-start; align-items: center; margin-bottom: 40px; margin-top: 10px;">
            <img src="https://media.cleanshot.cloud/media/77810/cXgcwwPSmx27WoYSQv7G7gFENpLvlomQ4MXWQv6Y.jpeg?Expires=1757417427&Signature=eQFhFYeFleQDwUtM9zhE1IYLl2s6MtjsmwVib-D7Ly~vNJBqzmpcMhCXP9v5C3K6OqOMLqbzYebOfLXv4IQgSIOwhRSWK7V6Ob39eVJVVZoZywQ4wkcxrVh1tcCjkrVq6ocpWUiyhun~FpfUFWF9UANgT3n8dmFKULb0~1u71RsMjutd2sEO4fkwVD0EC~~-3c53LS-izQSUKP5mDhruga6fSAxiY2FTzfpL~JDto0d2DK4TndMfqXPgXDCecg8ga95~5hTTZtuMBZuJgzGdET8uvO~3igPtbL6HrYOCBdJbIYc~beybVbTmQ1CnDukOB1e-KXgeUt5p1alAr6igVg__&Key-Pair-Id=K269JMAT9ZF4GZ" width="220">
        </div>
        """, unsafe_allow_html=True)
        
        # Chat Management (moved to top)
        with st.expander("💬 Chat", expanded=False):
            # Save current chat
            if len(st.session_state.messages) > 0:
                chat_name = st.text_input("Chat name:", placeholder="Enter chat name")
                if st.button("💾 Save Chat", use_container_width=True):
                    if chat_name.strip():
                        filepath = save_chat_history(chat_name.strip(), st.session_state.messages)
                        if filepath:
                            st.success(f"✅ Chat saved successfully!")
                        else:
                            st.error("❌ Error saving chat")
                    else:
                        st.warning("⚠️ Please enter a chat name")
            
            # New chat button
            if st.button("➕ New Chat", use_container_width=True):
                st.session_state.messages = []
                st.rerun()
            
            # Load saved chats
            saved_chats = get_saved_chats()
            if saved_chats:
                st.selectbox(
                    "📁 Load Previous Chat:",
                    options=["Select a chat..."] + [f"{chat['name']} ({chat['message_count']} msgs)" for chat in saved_chats],
                    key="chat_selector"
                )
                
                if st.session_state.get("chat_selector") and st.session_state.chat_selector != "Select a chat...":
                    selected_index = [f"{chat['name']} ({chat['message_count']} msgs)" for chat in saved_chats].index(st.session_state.chat_selector)
                    if st.button("📂 Load Chat", use_container_width=True):
                        loaded_messages = load_chat_history(saved_chats[selected_index]['filepath'])
                        if loaded_messages:
                            st.session_state.messages = loaded_messages
                            st.success("✅ Chat loaded successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Error loading chat")
        
        # Database Status
        with st.expander("⚡️ Data", expanded=True):
            # Display stats
            st.metric("Status", stats["status"])
            st.metric("Documents", stats["documents"])
            st.metric("Text Chunks", stats["chunks"])
            
            # Database controls
            st.markdown("**🔧 Database Controls**")
            
            if st.button("🔄 Rebuild Database", use_container_width=True):
                with st.spinner("Rebuilding entire database from all files..."):
                    try:
                        # Clear any existing database connections
                        if os.path.exists(CHROMA_PATH):
                            shutil.rmtree(CHROMA_PATH)
                            time.sleep(0.5)  # Give time for cleanup
                        
                        # Rebuild the database
                        rebuild_database()
                        st.success("✅ Database rebuilt successfully from all documents!")
                        time.sleep(0.5)  # Give time for database to settle
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
            
            if st.button("🗑️ Clear Database", use_container_width=True):
                if os.path.exists(CHROMA_PATH):
                    shutil.rmtree(CHROMA_PATH)
                    st.success("✅ Database cleared!")
                    st.rerun()
        
        # File Upload
        with st.expander("📁 Upload Lecture", expanded=False):
            uploaded_files = st.file_uploader(
                "Choose files",
                type=['pdf', 'txt', 'md'],
                accept_multiple_files=True,
                help="Upload PDF, TXT, or Markdown files"
            )
            
            if uploaded_files and st.button("📤 Upload Files", use_container_width=True):
                uploaded_count = 0
                uploaded_paths = []
                
                for uploaded_file in uploaded_files:
                    file_path = save_uploaded_file(uploaded_file)
                    if file_path:
                        uploaded_count += 1
                        uploaded_paths.append(file_path)
                
                if uploaded_paths:
                    with st.spinner("Processing uploaded files..."):
                        try:
                            chunks_added = add_new_documents(uploaded_paths)
                            st.success(f"✅ Uploaded {uploaded_count} files and added {chunks_added} chunks to database!")
                        except Exception as e:
                            st.error(f"❌ Error processing files: {str(e)}")
                            st.info("💡 Try using 'Rebuild Database' if the issue persists.")
                else:
                    st.error("❌ Failed to save uploaded files!")
        
        # Current Files
        with st.expander("📋 Documents", expanded=False):
            if os.path.exists(DATA_PATH):
                file_count = 0
                for root, dirs, files in os.walk(DATA_PATH):
                    for file in files:
                        if file.endswith(('.pdf', '.txt', '.md')):
                            file_count += 1
                            file_type = file.split('.')[-1].upper()
                            st.text(f"{file_type}: {file[:25]}...")
                
                if file_count == 0:
                    st.info("No files uploaded")
                    
                st.markdown(f"**Total files: {file_count}**")
            else:
                st.info("No files uploaded")
    
    # Right column: Main content
    with col2:
        # Header in right column
        st.title("Student 🧑🏼‍🎓 Lecture Assistant")
        st.markdown("Your personal assistant for lecture materials. You can ask questions about the recent lecture by Dr Rajab Ghandour.")
        st.markdown("---")
        
        st.subheader("💬 Chat with Your Assistant")
        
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
        
        # Chat input at the bottom of right column
        user_question = st.chat_input("I'm a Dr Rajab Ghandour AI Clone, Ask a question about your lecture...", key="right_chat_input")
        
        # Handle user input
        if user_question:
            # Add user message
            st.session_state.messages.append({"role": "user", "content": user_question})
            
            # Get current stats for the response
            current_stats = get_database_stats()
            
            # Get response
            if current_stats["chunks"] == 0:
                response = {
                    "answer": "No documents in database. Please upload some documents and rebuild the database first.",
                    "sources": []
                }
            else:
                with st.spinner("Reasoning..."):
                    response = query_documents(user_question)
            
            # Add assistant message
            st.session_state.messages.append({
                "role": "assistant", 
                "content": response["answer"],
                "sources": response["sources"]
            })
            
            st.rerun()

if __name__ == "__main__":
    main()