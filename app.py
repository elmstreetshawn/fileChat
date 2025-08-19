"""
PyWebView Desktop Frontend for PDF ChatBot
Clean desktop app using webview with Flask backend
"""

import webview
import threading
import time
import requests
import sys
import os

print("🔄 Importing backend components...")
try:
    from backend import app, settings
    print("✅ Backend imported successfully")
except Exception as e:
    print(f"❌ Failed to import backend: {e}")
    sys.exit(1)

class PDFChatBotApp:
    """Main desktop application class"""
    
    def __init__(self):
        self.backend_url = f"http://{settings.FLASK_HOST}:{settings.FLASK_PORT}"
        self.backend_thread = None
        self.window = None
    
    def start_backend(self):
        """Start Flask backend in a separate thread"""
        print("🔧 Starting Flask backend...")
        app.run(
            host=settings.FLASK_HOST,
            port=settings.FLASK_PORT,
            debug=False,
            use_reloader=False,
            threaded=True
        )
    
    def wait_for_backend(self, timeout=30):
        """Wait for backend to be ready"""
        print("⏳ Waiting for backend to start...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                response = requests.get(f"{self.backend_url}/api/health", timeout=1)
                if response.status_code == 200:
                    print("✅ Backend is ready!")
                    return True
            except requests.exceptions.RequestException:
                pass
            time.sleep(0.5)
        
        print("❌ Backend failed to start within timeout")
        return False
    
    def create_window(self):
        """Create the main application window"""
        print("🖥️  Creating application window...")
        self.window = webview.create_window(
            title='PDF ChatBot - Local AI Assistant',
            url=self.backend_url,
            width=1200,
            height=800,
            min_size=(800, 600),
            resizable=True,
            fullscreen=False,
            minimized=False,
            on_top=False
        )
        
        return self.window
    
    def run(self):
        """Start the complete application"""
        try:
            # Start backend in separate thread
            print("🚀 Starting backend thread...")
            self.backend_thread = threading.Thread(
                target=self.start_backend,
                daemon=True
            )
            self.backend_thread.start()
            
            # Wait for backend to be ready
            if not self.wait_for_backend():
                print("❌ Failed to start backend. Exiting.")
                sys.exit(1)
            
            # Create and start webview window
            print("🖥️  Starting desktop application...")
            self.create_window()
            
            # Auto-load models in a separate thread after window creation
            def delayed_model_load():
                time.sleep(3)  # Give the window time to load
                try:
                    print("🤖 Auto-loading AI models...")
                    response = requests.post(f"{self.backend_url}/api/models/load", timeout=60)
                    if response.status_code == 200:
                        print("✅ Models loaded successfully")
                    else:
                        print("⚠️  Failed to load models automatically")
                except Exception as e:
                    print(f"⚠️  Error auto-loading models: {e}")
            
            # Start model loading in background
            model_thread = threading.Thread(target=delayed_model_load, daemon=True)
            model_thread.start()
            
            # Start webview (this blocks until window is closed)
            print("🌐 Starting WebView...")
            webview.start(
                debug=False,
                http_server=False  # We're using our own Flask server
            )
            
        except KeyboardInterrupt:
            print("\n👋 Application interrupted by user")
        except Exception as e:
            print(f"❌ Error starting application: {e}")
            import traceback
            traceback.print_exc()
        finally:
            print("🛑 Shutting down...")

def main():
    """Main entry point"""
    print("📄 PDF ChatBot - Desktop Application")
    print("=" * 50)
    print("🔧 Backend: Flask + ChromaDB")
    print("🖥️  Frontend: PyWebView")
    print("🤖 AI: Local models (offline)")
    print("=" * 50)
    print("ℹ️  Note: ChromaDB telemetry warnings are harmless and can be ignored")
    print("=" * 50)
    
    # Create and run application
    app_instance = PDFChatBotApp()
    app_instance.run()

if __name__ == '__main__':
    main()
