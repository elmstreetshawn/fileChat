# Quick Start Guide

## Installation Instructions

### 1. Create Virtual Environment (Recommended)
```bash
python -m venv fileChat_env
fileChat_env\Scripts\activate  # Windows
# source fileChat_env/bin/activate  # Linux/Mac
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Install Tesseract OCR

**Windows:**
1. Download from: https://github.com/UB-Mannheim/tesseract/wiki
2. Install to default location: `C:\Program Files\Tesseract-OCR\`
3. The app will auto-detect the installation

**Linux:**
```bash
sudo apt update
sudo apt install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

### 4. Test Installation
```bash
python test_setup.py
```

### 5. Run the Application
```bash
streamlit run app.py
```

## Recommended Models

### For Limited Hardware (4-8GB RAM):
- **Chat Model**: `microsoft/DialoGPT-small` (117MB)
- **Embedding**: `sentence-transformers/all-MiniLM-L6-v2` (90MB)

### For Better Performance (8-16GB RAM):
- **Chat Model**: `microsoft/DialoGPT-medium` (345MB)
- **Embedding**: `sentence-transformers/all-MiniLM-L6-v2` (90MB)

### For High Quality (16GB+ RAM):
- **Chat Model**: `microsoft/Phi-3-mini-4k-instruct` (7.6GB)
- **Embedding**: `sentence-transformers/all-MiniLM-L6-v2` (90MB)

## Usage

1. **Upload PDF**: Use the sidebar to upload your PDF document
2. **Load Models**: Click "Load Models" (first run will download from HuggingFace)
3. **Chat**: Ask questions about your document
4. **Multiple Documents**: Upload multiple PDFs and switch between them

## Features

- ✅ **Offline Operation**: Everything runs locally
- ✅ **OCR Support**: Extract text from scanned PDFs
- ✅ **Smart Chunking**: Intelligent text segmentation
- ✅ **Vector Search**: Find relevant document sections
- ✅ **Chat History**: Maintains conversation context
- ✅ **Multiple Documents**: Manage multiple PDFs
- ✅ **Web Interface**: User-friendly Streamlit UI

## Troubleshooting

### Common Issues:

1. **"Import could not be resolved"** errors in VS Code:
   - These are normal before installing dependencies
   - Run `pip install -r requirements.txt` to fix

2. **Tesseract not found**:
   - Ensure Tesseract is installed and in PATH
   - On Windows, check `C:\Program Files\Tesseract-OCR\`

3. **Out of memory errors**:
   - Use smaller model (DialoGPT-small)
   - Reduce chunk size in settings
   - Close other applications

4. **Slow performance**:
   - First run downloads models (can take time)
   - Consider GPU support for faster inference
   - Use CPU-optimized models for better CPU performance

## Advanced Configuration

Edit `config/settings.py` to customize:
- Model names and paths
- Chunk sizes and overlap
- Similarity thresholds
- Maximum file sizes

## Development

The project structure is modular:
- `core/pdf_processor.py` - PDF text extraction
- `core/embeddings.py` - Vector embeddings and search
- `core/chatbot.py` - AI model inference
- `core/database.py` - Document and chat management
- `app.py` - Streamlit web interface
