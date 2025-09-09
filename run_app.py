#!/usr/bin/env python3
"""
Startup script for the RAG Document Assistant
"""
import subprocess
import sys
import os

def main():
    """Run the Streamlit app"""
    try:
        # Change to the app directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(app_dir)
        
        print("🚀 Starting RAG Document Assistant...")
        print("📱 The web interface will open in your browser")
        print("🔗 URL: http://localhost:8501")
        print("\n💡 Features:")
        print("   • Upload PDF, TXT, and Markdown files")
        print("   • Ask questions about your documents")
        print("   • Manage your document database")
        print("   • View sources and context for answers")
        print("\n⚠️  Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Run Streamlit
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.address", "localhost",
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false"
        ])
        
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down RAG Document Assistant...")
    except Exception as e:
        print(f"❌ Error starting the app: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()