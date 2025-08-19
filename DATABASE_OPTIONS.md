# Database Options for PDF ChatBot

## Current Implementation Overview

The PDF ChatBot supports **three different database backends**:

### 1. **ChromaDB** (Recommended) 🏆
- **File**: `core/chroma_database.py`
- **Initialization**: Automatic in `ChromaDocumentDatabase.__init__()`
- **What it uses**: ChromaDB vector database
- **Storage location**: `vector_db/chroma_db/`

**Features:**
✅ **Automatic embeddings** - No need to manage embeddings separately  
✅ **Built-in semantic search** - Native vector similarity search  
✅ **Unified storage** - Documents, chunks, and embeddings in one system  
✅ **Easy API** - Simple to use and maintain  
✅ **Persistent storage** - Data survives app restarts  

**Installation:**
```bash
pip install chromadb==0.4.22
```

**Use Case:** Best for most users - handles everything automatically.

---

### 2. **SQLite3** (Lightweight) 🪶
- **File**: `core/sqlite_database.py`
- **Initialization**: Automatic in `SQLiteDocumentDatabase.__init__()`
- **What it uses**: SQLite3 (built into Python) + FAISS for embeddings
- **Storage location**: `vector_db/documents.db` + FAISS files

**Features:**
✅ **No extra dependencies** - Uses built-in SQLite3  
✅ **Excellent metadata management** - Full SQL capabilities  
✅ **Lightweight** - Minimal memory footprint  
✅ **Fast text search** - SQL queries for document search  
✅ **Structured data** - Proper relational database schema  

**Tables Created:**
- `documents` - Document metadata and file info
- `document_chunks` - Text chunks with references
- `chat_history` - Conversation history

**Use Case:** Perfect for minimal dependencies and custom control.

---

### 3. **FAISS + JSON** (Original) 📁
- **File**: `core/database.py`
- **Initialization**: Manual in `DocumentDatabase.__init__()`
- **What it uses**: JSON files + FAISS vector index
- **Storage location**: `vector_db/documents.json` + `*.faiss` files

**Features:**
✅ **High-performance vector search** - Optimized FAISS indexing  
✅ **Simple file storage** - Easy to backup and understand  
✅ **Proven technology** - Battle-tested in production  
✅ **Memory efficient** - Good for large datasets  

**Use Case:** When you need maximum vector search performance.

---

## How to Choose and Switch

### Configuration
Edit `config/settings.py`:

```python
class Settings:
    # Database Configuration - Choose one:
    DATABASE_TYPE = "chromadb"    # Recommended
    DATABASE_TYPE = "sqlite"     # Lightweight  
    DATABASE_TYPE = "faiss"      # High performance
```

### Factory Pattern
The app uses a factory pattern in `core/database_factory.py`:

```python
from core.database_factory import create_database, create_chat_history

# Automatically creates the right database based on settings
db = create_database()
chat = create_chat_history()
```

### Current App Integration
In `app.py`, the databases are initialized like this:

```python
# Current implementation (lines 16-20):
self.document_db = DocumentDatabase()        # JSON + manual
self.chat_history = ChatHistory()            # In-memory

# With factory pattern:
self.document_db = create_database()         # Auto-selected
self.chat_history = create_chat_history()   # Auto-selected
```

---

## Recommendations by Use Case

### 🏆 **General Use (Recommended): ChromaDB**
```python
DATABASE_TYPE = "chromadb"
```
- **Best for**: Most users who want everything to "just work"
- **Setup**: `pip install chromadb`
- **Benefits**: Automatic embeddings, semantic search, unified storage

### 🪶 **Minimal Dependencies: SQLite3**
```python
DATABASE_TYPE = "sqlite"  
```
- **Best for**: Deployment where you can't install additional packages
- **Setup**: No extra dependencies (SQLite3 built into Python)
- **Benefits**: Lightweight, full SQL, excellent metadata management

### ⚡ **High Performance: FAISS + JSON**
```python
DATABASE_TYPE = "faiss"
```
- **Best for**: Large datasets, custom embedding control
- **Setup**: Already included in requirements.txt
- **Benefits**: Maximum vector search performance, proven scalability

---

## Migration Between Databases

The `database_factory.py` includes a basic migration function:

```python
from core.database_factory import migrate_database

# Migrate from SQLite to ChromaDB
migrate_database("sqlite", "chromadb")
```

---

## Current Status in Your Project

**Currently using**: Original FAISS + JSON implementation in `app.py`

**To switch to ChromaDB** (recommended):
1. Change `settings.py`: `DATABASE_TYPE = "chromadb"`
2. Update `app.py` imports:
   ```python
   from core.database_factory import create_database, create_chat_history
   
   # Replace lines 16-20:
   self.document_db = create_database()
   self.chat_history = create_chat_history()
   ```
3. Install ChromaDB: `pip install chromadb`

**To switch to SQLite3** (lightweight):
1. Change `settings.py`: `DATABASE_TYPE = "sqlite"`
2. Same `app.py` changes as above
3. No additional installation needed

The factory pattern makes switching databases a simple configuration change!
