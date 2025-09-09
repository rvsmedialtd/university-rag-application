# 🤖 RAG Document Assistant - Web Interface

A user-friendly web interface for your RAG (Retrieval-Augmented Generation) application.

## 🚀 Quick Start

### Method 1: Using the startup script
```bash
python run_app.py
```

### Method 2: Direct Streamlit command
```bash
streamlit run app.py
```

Then open your browser to: **http://localhost:8501**

## ✨ Features

### 📁 Document Management
- **Upload Files**: Drag & drop or browse to upload PDF, TXT, and Markdown files
- **Auto Organization**: Files are automatically organized by type:
  - PDFs → `data/pdfs/`
  - Markdown → `data/articles/`
  - Text files → `data/manuals/`
- **View Current Documents**: See all documents currently in your database

### 💬 Smart Q&A
- **Natural Language Queries**: Ask questions in plain English
- **Context-Aware Answers**: Get answers based on your document content
- **Source Attribution**: See which documents were used for each answer
- **Context Viewer**: Expand to see the exact text used to generate answers

### 🔧 Database Management
- **Real-time Status**: See database statistics and status
- **Rebuild Database**: Process new documents and update the search index
- **Clear Database**: Remove all processed data and start fresh
- **Chunk Counting**: Monitor how many text chunks are in your database

### 💡 Example Questions
- Pre-built example questions to get you started
- Click any example to see it in action
- Works with your existing documents

## 🎯 How to Use

1. **Upload Documents**:
   - Click "Choose files to upload" 
   - Select your PDF, TXT, or Markdown files
   - Click "Upload Files"

2. **Rebuild Database**:
   - Click "Rebuild Database" in the sidebar
   - Wait for processing to complete
   - Database status will update automatically

3. **Ask Questions**:
   - Type your question in the text area
   - Click "Search Documents"
   - Get instant answers with sources

## 📊 Database Status Indicators

- **✅ Database ready**: Everything is working, showing number of chunks
- **⚠️ No database found**: Need to rebuild database
- **❌ Error**: Check your OpenAI API key and dependencies

## 🔑 Requirements

- OpenAI API key (set in `.env` file)
- Python dependencies (automatically installed)
- Internet connection for OpenAI API calls

## 🎨 Interface Overview

### Left Panel: Document Management
- Upload new files
- View current documents
- File organization by type

### Right Panel: Q&A Interface
- Ask questions
- View answers with sources
- Expandable context viewer

### Sidebar: System Control
- Database statistics
- Management controls
- System status

## 🛠️ Troubleshooting

### "No documents in database" error
- Upload some documents first
- Click "Rebuild Database"
- Wait for processing to complete

### "Error querying documents" 
- Check your `.env` file has `OPENAI_API_KEY`
- Ensure you have internet connection
- Try rebuilding the database

### Files not appearing
- Make sure files are PDF, TXT, or MD format
- Click "Rebuild Database" after uploading
- Check the file uploaded successfully

## 🎉 Tips for Best Results

1. **Upload diverse documents** for comprehensive knowledge
2. **Ask specific questions** for better answers
3. **Rebuild database** after uploading new files
4. **Check sources** to verify answer accuracy
5. **Use example questions** to get started quickly

Enjoy your intelligent document assistant! 🤖📚