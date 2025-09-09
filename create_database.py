# from langchain.document_loaders import DirectoryLoader
from langchain_community.document_loaders import DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
# from langchain.embeddings import OpenAIEmbeddings
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from dotenv import load_dotenv
import os
import shutil

# Load environment variables
load_dotenv()

CHROMA_PATH = "chroma"
DATA_PATH = "data"


def main():
    generate_data_store()


def generate_data_store():
    documents = load_documents()
    chunks = split_text(documents)
    save_to_chroma(chunks)


def rebuild_database():
    """Completely rebuild the database from all documents"""
    generate_data_store()


def add_new_documents(file_paths: list[str]):
    """Add new documents to existing database"""
    return process_new_documents(file_paths)


def load_documents():
    # Load documents from multiple file formats
    all_documents = []
    supported_formats = {
        "**/*.md": "Markdown",
        "**/*.txt": "Text", 
        "**/*.pdf": "PDF"
    }
    
    for glob_pattern, format_name in supported_formats.items():
        try:
            loader = DirectoryLoader(DATA_PATH, glob=glob_pattern)
            docs = loader.load()
            if docs:
                all_documents.extend(docs)
                print(f"Loaded {len(docs)} {format_name} files")
        except Exception as e:
            print(f"Warning: Could not load {format_name} files: {e}")
    
    print(f"Total documents loaded: {len(all_documents)}")
    return all_documents


def split_text(documents: list[Document]):
    if not documents:
        print("No documents to process.")
        return []
        
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=100,
        length_function=len,
        add_start_index=True,
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Split {len(documents)} documents into {len(chunks)} chunks.")

    if len(chunks) > 10:
        document = chunks[10]
        print(document.page_content)
        print(document.metadata)
    elif len(chunks) > 0:
        document = chunks[0]
        print("Sample chunk:")
        print(document.page_content)
        print(document.metadata)

    return chunks


def save_to_chroma(chunks: list[Document]):
    # Clear out the database first.
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)

    # Create a new DB from the documents.
    embedding_function = OpenAIEmbeddings()
    db = Chroma.from_documents(
        chunks, embedding_function, persist_directory=CHROMA_PATH
    )
    db.persist()
    print(f"Saved {len(chunks)} chunks to {CHROMA_PATH}.")


def add_to_chroma(chunks: list[Document]):
    """Add new documents to existing ChromaDB without clearing it"""
    embedding_function = OpenAIEmbeddings()
    
    if os.path.exists(CHROMA_PATH):
        # Load existing database
        db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)
        # Add new documents
        db.add_documents(chunks)
        print(f"Added {len(chunks)} new chunks to existing database.")
    else:
        # Create new database if it doesn't exist
        db = Chroma.from_documents(
            chunks, embedding_function, persist_directory=CHROMA_PATH
        )
        print(f"Created new database with {len(chunks)} chunks.")
    
    return db


def process_new_documents(file_paths: list[str]):
    """Process specific files and add them to the database"""
    documents = []
    
    for file_path in file_paths:
        try:
            if file_path.endswith('.pdf'):
                from langchain_community.document_loaders import PyPDFLoader
                loader = PyPDFLoader(file_path)
            elif file_path.endswith('.txt'):
                from langchain_community.document_loaders import TextLoader
                loader = TextLoader(file_path)
            elif file_path.endswith(('.md', '.markdown')):
                from langchain_community.document_loaders import TextLoader
                loader = TextLoader(file_path)
            else:
                print(f"Unsupported file type: {file_path}")
                continue
                
            docs = loader.load()
            documents.extend(docs)
            print(f"Loaded {len(docs)} documents from {file_path}")
        except Exception as e:
            print(f"Error loading {file_path}: {str(e)}")
    
    if documents:
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=500,
        )
        chunks = text_splitter.split_documents(documents)
        print(f"Split {len(documents)} documents into {len(chunks)} chunks.")
        
        # Add to existing database
        add_to_chroma(chunks)
        return len(chunks)
    
    return 0


if __name__ == "__main__":
    main()
