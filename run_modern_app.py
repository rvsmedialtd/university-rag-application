#!/usr/bin/env python3
"""
Startup script for the Modern RAG Document Assistant
"""
import subprocess
import sys
import os

def main():
    """Run the Modern Streamlit app"""
    try:
        # Change to the app directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(app_dir)
        
        print("🚀 Starting Modern RAG Document Assistant...")
        print("✨ Clean modern interface with dark theme")
        print("📱 The web interface will open in your browser")
        print("🔗 URL: http://localhost:8501")
        print("\n🎨 Features:")
        print("   • Modern dark theme design")
        print("   • Built-in chat interface (st.chat_input)")
        print("   • Left panel: Database management and uploads")
        print("   • Right panel: Chat with documents")
        print("   • Real-time statistics and file browser")
        print("   • Source attribution in responses")
        print("\n⚠️  Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Run Streamlit with the modern app
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app_modern.py",
            "--server.address", "localhost",
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false",
            "--theme.base", "dark"
        ])
        
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down Modern RAG Document Assistant...")
    except Exception as e:
        print(f"❌ Error starting the app: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()