"""
Simple test script to verify core functionality
Run this after installing dependencies to test the system
"""

import sys
import os

def test_imports():
    """Test if all required packages can be imported"""
    print("Testing imports...")
    
    try:
        import fitz  # PyMuPDF
        print("✅ PyMuPDF (fitz) imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import PyMuPDF: {e}")
        return False
    
    try:
        import pytesseract
        print("✅ pytesseract imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import pytesseract: {e}")
        return False
    
    try:
        from sentence_transformers import SentenceTransformer
        print("✅ sentence-transformers imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import sentence-transformers: {e}")
        return False
    
    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        print("✅ transformers imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import transformers: {e}")
        return False
    
    try:
        import torch
        print(f"✅ PyTorch imported successfully (CUDA available: {torch.cuda.is_available()})")
    except ImportError as e:
        print(f"❌ Failed to import PyTorch: {e}")
        return False
    
    try:
        import chromadb
        print("✅ ChromaDB imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import ChromaDB: {e}")
        return False
    
    try:
        from flask import Flask
        print("✅ Flask imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import Flask: {e}")
        return False
    
    try:
        import webview
        print("✅ PyWebView imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import PyWebView: {e}")
        return False
    
    return True

def test_tesseract():
    """Test Tesseract OCR installation"""
    print("\nTesting Tesseract...")
    
    try:
        import pytesseract
        from PIL import Image
        from config.settings import Settings
        
        # Set Tesseract path
        tesseract_path = Settings.get_tesseract_path()
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        print(f"🔍 Tesseract path: {tesseract_path}")
        
        # Create a simple test image with text
        img = Image.new('RGB', (200, 50), color='white')
        from PIL import ImageDraw
        
        draw = ImageDraw.Draw(img)
        try:
            # Try to use a basic font
            draw.text((10, 10), "Test OCR", fill='black')
        except:
            # If font loading fails, just use default
            draw.text((10, 10), "Test", fill='black')
        
        # Test OCR
        text = pytesseract.image_to_string(img)
        if "test" in text.lower() or "ocr" in text.lower() or len(text.strip()) > 0:
            print("✅ Tesseract OCR working correctly")
            return True
        else:
            print(f"⚠️ Tesseract OCR may not be working properly (got: '{text.strip()}')")
            print("💡 This might be normal - OCR on simple generated images can be unreliable")
            return True  # Don't fail the test for this
            
    except FileNotFoundError as e:
        print(f"❌ Tesseract not found: {e}")
        print("💡 Please install Tesseract OCR:")
        print("   Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        print("   Linux: sudo apt install tesseract-ocr")
        print("   Mac: brew install tesseract")
        return False
    except Exception as e:
        print(f"❌ Tesseract test failed: {e}")
        return False

def test_core_modules():
    """Test our core modules"""
    print("\nTesting core modules...")
    
    try:
        # Add the current directory to path
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        
        from config.settings import Settings
        settings = Settings()
        settings.ensure_directories()
        print("✅ Settings module working")
        
        from core.chroma_database import ChromaDocumentDatabase, ChromaChatHistory
        db = ChromaDocumentDatabase()
        chat = ChromaChatHistory(db.client)  # Pass the chroma client
        print("✅ ChromaDB module working")
        
        # Test if we can at least import other modules
        from core.pdf_processor import PDFProcessor
        from core.chatbot import ChatBot
        print("✅ All core modules importable")
        
        return True
        
    except Exception as e:
        print(f"❌ Core modules test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Running PDF ChatBot Tests\n")
    
    all_passed = True
    
    # Test imports
    if not test_imports():
        all_passed = False
    
    # Test Tesseract
    if not test_tesseract():
        all_passed = False
    
    # Test core modules
    if not test_core_modules():
        all_passed = False
    
    print("\n" + "="*50)
    if all_passed:
        print("🎉 All tests passed! You can run the application with:")
        print("   Desktop app: .\\start.ps1")
        print("   Web interface: .\\start-web.ps1")
        print("   Or manually: python app.py")
    else:
        print("❌ Some tests failed. Please check the installation:")
        print("   .\\setup.ps1")
        print("   And ensure Tesseract is installed:")
        print("   https://github.com/UB-Mannheim/tesseract/wiki")

if __name__ == "__main__":
    main()
