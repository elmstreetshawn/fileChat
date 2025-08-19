import os
from typing import Optional

class Settings:
    # Model Configuration
    # Available models (uncomment the one you want to use):
    
    # Option 1: Qwen 2.5 3B - Very good for Q&A, fast inference, reliable
    CHAT_MODEL_NAME = "Qwen/Qwen2.5-3B-Instruct"
    
    # Option 2: Official Llama 3.2 3B - Excellent for Q&A  
    # CHAT_MODEL_NAME = "meta-llama/Llama-3.2-3B-Instruct"
    
    # Option 3: DeepSeek Coder V2 Lite - Good for technical documents
    # CHAT_MODEL_NAME = "deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct"
    
    # Option 4: Falcon 7B - Alternative good model
    # CHAT_MODEL_NAME = "tiiuae/falcon-7b-instruct"
    
    EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Database Configuration - ChromaDB only
    DATABASE_TYPE = "chromadb"
    
    # Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    MODELS_DIR = os.path.join(BASE_DIR, "models")
    UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
    VECTOR_DB_DIR = os.path.join(BASE_DIR, "vector_db")
    
    # Flask Configuration
    FLASK_HOST = "127.0.0.1"
    FLASK_PORT = 5000
    FLASK_DEBUG = False
    
    # PDF Processing
    CHUNK_SIZE = 512  # Characters per text chunk (reduced for better chunking)
    CHUNK_OVERLAP = 100  # Overlap between chunks
    MAX_FILE_SIZE_MB = 50  # Maximum PDF file size
    
    # OCR Settings
    TESSERACT_CMD: Optional[str] = None  # Will auto-detect
    OCR_LANGUAGES = ["eng"]  # Tesseract language codes
    
    # Vector Search
    TOP_K_RESULTS = 8  # Number of similar chunks to retrieve (increased)
    SIMILARITY_THRESHOLD = 0.5  # Minimum similarity score (lowered for better recall)
    
    # Chat Settings
    MAX_RESPONSE_LENGTH = 256  # Shorter responses for better quality
    TEMPERATURE = 0.3  # Lower temperature for more focused answers
    TOP_P = 0.9
    
    # UI Settings
    PAGE_TITLE = "Local PDF ChatBot"
    PAGE_ICON = "📄"
    
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories if they don't exist"""
        for directory in [cls.MODELS_DIR, cls.UPLOADS_DIR, cls.VECTOR_DB_DIR]:
            os.makedirs(directory, exist_ok=True)
    
    @classmethod
    def get_tesseract_path(cls):
        """Auto-detect Tesseract installation path"""
        if cls.TESSERACT_CMD:
            return cls.TESSERACT_CMD
            
        # Common Windows paths
        username = os.environ.get('USERNAME', '')
        windows_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
        
        # Add user-specific path if username exists
        if username:
            windows_paths.append(f"C:\\Users\\{username}\\AppData\\Local\\Tesseract-OCR\\tesseract.exe")
        
        for path in windows_paths:
            if os.path.exists(path):
                cls.TESSERACT_CMD = path  # Cache the found path
                return path
        
        # For Linux/Mac, assume it's in PATH
        import shutil
        tesseract_in_path = shutil.which("tesseract")
        if tesseract_in_path:
            return tesseract_in_path
            
        # If still not found, return default and let pytesseract handle the error
        return "tesseract"
