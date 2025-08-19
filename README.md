# Local PDF Chat Bot

A streamlined, local PDF parser and chatbot that allows you to upload PDFs and ask questions about their content using completely offline AI models.

## Architecture

- 🔧 **Backend**: Flask REST API with ChromaDB vector database
- 🖥️ **Frontend**: PyWebView desktop application with HTML/CSS/JS interface
- 🤖 **AI Models**: Local Sentence Transformers + HuggingFace models
- 🗄️ **Database**: ChromaDB (unified document and vector storage)

## Features

- 📄 PDF text extraction using PyMuPDF
- 🔍 OCR support with Tesseract for scanned documents
- 🤖 Local AI models for question answering
- 💾 Offline vector search using ChromaDB
- 🖥️ Native desktop interface with PyWebView
- 🔒 Completely local and private

## Recommended Models

### Conversational AI
- **Lightweight**: `microsoft/DialoGPT-small` (117MB)
- **Medium**: `microsoft/DialoGPT-medium` (345MB)
- **High Quality**: `microsoft/Phi-3-mini-4k-instruct` (7.6GB)

### Embeddings
- `sentence-transformers/all-MiniLM-L6-v2` (90MB)

## Installation

1. **Clone and navigate to directory**:
```bash
git clone <repository-url>
cd fileChat
```

2. **Create virtual environment**:
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Install Tesseract OCR**:
   - **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
   - **Linux**: `sudo apt install tesseract-ocr`
   - **Mac**: `brew install tesseract`

5. **Test installation**:
```bash
python test_setup.py
```

## Usage

### Desktop Application (Recommended)
```bash
# Windows
.\start.ps1

# Linux/Mac
python app.py
```

### Web Interface (Alternative)
```bash
# Windows  
.\start-web.ps1

# Linux/Mac
python backend.py
# Then open http://localhost:5000 in browser
```

## Project Structure

```
fileChat/
├── app.py                     # PyWebView desktop app
├── backend.py                 # Flask REST API server
├── frontend/
│   └── index.html            # Web interface
├── core/
│   ├── pdf_processor.py      # PDF extraction and OCR
│   ├── chroma_database.py    # ChromaDB integration
│   ├── chatbot.py           # AI model inference
│   └── embeddings.py        # Legacy (not used with ChromaDB)
├── config/
│   └── settings.py          # Configuration
├── models/                  # Local model storage
├── uploads/                 # PDF file storage
├── vector_db/              # ChromaDB storage
├── requirements.txt
└── README.md
```

## API Endpoints

- `GET /api/health` - Health check
- `POST /api/models/load` - Load AI models
- `GET /api/documents` - List all documents
- `POST /api/documents/upload` - Upload and process PDF
- `GET /api/documents/<id>` - Get document info
- `DELETE /api/documents/<id>` - Delete document
- `POST /api/chat/<id>` - Chat with document
- `GET /api/chat/<id>/history` - Get chat history
- `POST /api/search` - Search across documents
- `GET /api/stats` - Get system statistics

## Why This Architecture?

**ChromaDB Only**: Unified storage for documents, embeddings, and metadata. No need for separate FAISS indices or JSON files.

**Flask Backend**: Clean REST API that can be used by any frontend or integrated into other applications.

**PyWebView Frontend**: Native desktop feel while using modern web technologies. No browser dependencies.

**No Bloat**: Removed Streamlit, Gradio, SQLite options, and FAISS complexity. Focus on core functionality.

## Configuration

Edit `config/settings.py` to customize:

```python
class Settings:
    # Model Configuration
    CHAT_MODEL_NAME = "microsoft/DialoGPT-medium"
    EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Flask Configuration
    FLASK_HOST = "127.0.0.1"
    FLASK_PORT = 5000
    
    # PDF Processing
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    MAX_FILE_SIZE_MB = 50
```
