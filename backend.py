"""
Flask backend for PDF ChatBot
Clean, focused API using ChromaDB for storage
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import tempfile
import uuid
import warnings
from datetime import datetime
from typing import Dict, List, Optional

# Suppress ChromaDB telemetry warnings before importing
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"] = "False"
warnings.filterwarnings("ignore", category=UserWarning, module="chromadb")
warnings.filterwarnings("ignore", message=".*telemetry.*")

# Import our core modules
from core.pdf_processor import PDFProcessor
from core.chroma_database import ChromaDocumentDatabase, ChromaChatHistory
from core.chatbot import ChatBot
from config.settings import Settings

app = Flask(__name__)
CORS(app)

# Global instances
settings = Settings()
settings.ensure_directories()

pdf_processor = PDFProcessor()
database = ChromaDocumentDatabase()
chatbot = ChatBot()
chat_history = None  # Will initialize after database

# Model loading status
models_loaded = {"status": False, "embedding": False, "chat": False}

def init_chat_history():
    """Initialize chat history after database is ready"""
    global chat_history
    if chat_history is None:
        chat_history = ChromaChatHistory(database.client)

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "database": "chromadb",
        "models_loaded": models_loaded,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/models/load', methods=['POST'])
def load_models():
    """Load AI models"""
    global models_loaded
    
    try:
        # Load embedding model (needed for ChromaDB)
        embedding_loaded = True  # ChromaDB handles this automatically
        
        # Load chat model
        chat_loaded = chatbot.load_chat_model()
        
        models_loaded = {
            "status": embedding_loaded and chat_loaded,
            "embedding": embedding_loaded,
            "chat": chat_loaded
        }
        
        if models_loaded["status"]:
            init_chat_history()
            return jsonify({"success": True, "message": "Models loaded successfully"})
        else:
            return jsonify({"success": False, "message": "Failed to load some models"}), 500
            
    except Exception as e:
        return jsonify({"success": False, "message": f"Error loading models: {str(e)}"}), 500

@app.route('/api/models/status', methods=['GET'])
def model_status():
    """Get model loading status"""
    return jsonify(models_loaded)

@app.route('/api/documents', methods=['GET'])
def list_documents():
    """Get list of all documents"""
    try:
        documents = database.list_documents()
        return jsonify({"success": True, "documents": documents})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/documents/upload', methods=['POST'])
def upload_document():
    """Upload and process a PDF document"""
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "message": "No file provided"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "message": "No file selected"}), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({"success": False, "message": "Only PDF files are allowed"}), 400
        
        use_ocr = request.form.get('use_ocr', 'false').lower() == 'true'
        
        # Save uploaded file
        filename = f"{uuid.uuid4()}_{file.filename}"
        file_path = os.path.join(settings.UPLOADS_DIR, filename)
        file.save(file_path)
        
        try:
            # Validate PDF
            pdf_processor.validate_pdf(file_path)
            
            # Extract text
            text, metadata = pdf_processor.extract_text_from_pdf(file_path, use_ocr=use_ocr)
            print(f"Extracted {len(text)} characters from PDF")
            
            # Create chunks
            chunks = pdf_processor.chunk_text(text)
            
            # Generate document ID
            doc_id = f"doc_{uuid.uuid4().hex[:12]}"
            
            # Add to ChromaDB
            document_metadata = {
                "file_name": file.filename,
                "file_path": file_path,
                "upload_date": datetime.now().isoformat(),
                **metadata
            }
            
            success = database.add_document(doc_id, chunks, {}, document_metadata)
            
            if success:
                return jsonify({
                    "success": True,
                    "doc_id": doc_id,
                    "message": f"Document processed successfully ({len(chunks)} chunks created)",
                    "metadata": metadata
                })
            else:
                # Clean up on failure
                if os.path.exists(file_path):
                    os.remove(file_path)
                return jsonify({"success": False, "message": "Failed to process document"}), 500
                
        except Exception as e:
            # Clean up on error
            if os.path.exists(file_path):
                os.remove(file_path)
            raise e
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/documents/<doc_id>', methods=['GET'])
def get_document(doc_id):
    """Get document information"""
    try:
        # Get document info from ChromaDB
        documents = database.list_documents()
        doc_info = next((doc for doc in documents if doc['id'] == doc_id), None)
        
        if doc_info:
            return jsonify({"success": True, "document": doc_info})
        else:
            return jsonify({"success": False, "message": "Document not found"}), 404
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/documents/<doc_id>', methods=['DELETE'])
def delete_document(doc_id):
    """Delete a document"""
    try:
        success = database.remove_document(doc_id)
        
        if success:
            # Also clear chat history
            if chat_history:
                # Note: ChromaChatHistory doesn't have clear_history method yet
                # We could implement it or just leave the chat history
                pass
            
            return jsonify({"success": True, "message": "Document deleted successfully"})
        else:
            return jsonify({"success": False, "message": "Document not found"}), 404
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/chat/<doc_id>', methods=['POST'])
def chat_with_document(doc_id):
    """Chat with a specific document"""
    try:
        if not models_loaded["status"]:
            return jsonify({"success": False, "message": "Models not loaded"}), 400
        
        data = request.get_json()
        if not data or 'question' not in data:
            return jsonify({"success": False, "message": "Question is required"}), 400
        
        question = data['question']
        
        # Get relevant context from ChromaDB
        context = database.get_context_for_query(question, doc_id)
        
        # Get conversation history
        conversation_history = []
        if chat_history:
            history = chat_history.get_history(doc_id, limit=4)
            for exchange in history[-2:]:  # Last 2 exchanges for context
                conversation_history.extend([exchange['question'], exchange['answer']])
        
        # Generate response
        response = chatbot.generate_response(question, context, conversation_history)
        
        # Save to chat history
        if chat_history:
            chat_history.add_exchange(doc_id, question, response, context)
        
        return jsonify({
            "success": True,
            "question": question,
            "answer": response,
            "context_used": len(context) > 0,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/chat/<doc_id>/history', methods=['GET'])
def get_chat_history(doc_id):
    """Get chat history for a document"""
    try:
        if chat_history:
            history = chat_history.get_history(doc_id, limit=20)
            return jsonify({"success": True, "history": history})
        else:
            return jsonify({"success": True, "history": []})
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search_documents():
    """Search for similar content across documents"""
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({"success": False, "message": "Query is required"}), 400
        
        query = data['query']
        doc_id = data.get('doc_id')  # Optional: search within specific document
        top_k = data.get('top_k', 5)
        
        # Search using ChromaDB
        results = database.search_similar(query, doc_id, top_k)
        
        # Format results
        formatted_results = []
        for text, score, metadata in results:
            formatted_results.append({
                "text": text[:200] + "..." if len(text) > 200 else text,
                "full_text": text,
                "score": score,
                "doc_id": metadata.get('doc_id'),
                "chunk_index": metadata.get('chunk_index'),
                "file_name": metadata.get('file_name', '')
            })
        
        return jsonify({
            "success": True,
            "query": query,
            "results": formatted_results,
            "total_results": len(formatted_results)
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get database and system statistics"""
    try:
        stats = database.get_stats()
        
        # Add model info
        if models_loaded["status"]:
            model_info = chatbot.get_model_info()
            stats.update({
                "model_info": model_info,
                "models_loaded": models_loaded
            })
        
        return jsonify({"success": True, "stats": stats})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# Serve static files for frontend
@app.route('/')
def serve_frontend():
    """Serve the main frontend page"""
    response = send_from_directory('frontend', 'index.html')
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static frontend files"""
    response = send_from_directory('frontend', filename)
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "message": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"success": False, "message": "Internal server error"}), 500

if __name__ == '__main__':
    print("🚀 Starting PDF ChatBot Flask Backend...")
    print(f"📄 Database: ChromaDB")
    print(f"🌐 Server: http://{settings.FLASK_HOST}:{settings.FLASK_PORT}")
    print(f"📁 Uploads: {settings.UPLOADS_DIR}")
    print(f"💾 Vector DB: {settings.VECTOR_DB_DIR}")
    
    app.run(
        host=settings.FLASK_HOST,
        port=settings.FLASK_PORT,
        debug=settings.FLASK_DEBUG
    )
