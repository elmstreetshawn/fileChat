import sqlite3
import json
import os
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import pickle
import hashlib
from config.settings import Settings

class SQLiteDocumentDatabase:
    """Document and metadata storage using SQLite3"""
    
    def __init__(self):
        self.settings = Settings()
        self.db_path = os.path.join(self.settings.VECTOR_DB_DIR, "documents.db")
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize SQLite database with required tables"""
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Documents table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS documents (
                        id TEXT PRIMARY KEY,
                        file_name TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        upload_date TEXT NOT NULL,
                        total_pages INTEGER,
                        title TEXT,
                        author TEXT,
                        subject TEXT,
                        text_preview TEXT,
                        status TEXT DEFAULT 'processed',
                        metadata_json TEXT
                    )
                ''')
                
                # Document chunks table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS document_chunks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        doc_id TEXT NOT NULL,
                        chunk_index INTEGER NOT NULL,
                        chunk_text TEXT NOT NULL,
                        chunk_length INTEGER,
                        embedding_id TEXT,
                        FOREIGN KEY (doc_id) REFERENCES documents (id) ON DELETE CASCADE
                    )
                ''')
                
                # Chat history table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS chat_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        doc_id TEXT NOT NULL,
                        question TEXT NOT NULL,
                        answer TEXT NOT NULL,
                        context_used TEXT,
                        timestamp TEXT NOT NULL,
                        FOREIGN KEY (doc_id) REFERENCES documents (id) ON DELETE CASCADE
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON document_chunks(doc_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_doc_id ON chat_history(doc_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_timestamp ON chat_history(timestamp)')
                
                conn.commit()
                print("SQLite database initialized successfully")
                
        except Exception as e:
            print(f"Error initializing SQLite database: {e}")
            raise
    
    def add_document(self, file_path: str, metadata: Dict, text_preview: str = "") -> str:
        """Add a new document to the database"""
        try:
            doc_id = self._generate_doc_id(file_path)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO documents 
                    (id, file_name, file_path, upload_date, total_pages, title, author, 
                     subject, text_preview, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    doc_id,
                    os.path.basename(file_path),
                    file_path,
                    datetime.now().isoformat(),
                    metadata.get('total_pages', 0),
                    metadata.get('title', ''),
                    metadata.get('author', ''),
                    metadata.get('subject', ''),
                    text_preview[:500] + "..." if len(text_preview) > 500 else text_preview,
                    json.dumps(metadata)
                ))
                
                conn.commit()
                print(f"Added document {doc_id} to SQLite database")
                return doc_id
                
        except Exception as e:
            print(f"Error adding document to SQLite: {e}")
            return ""
    
    def add_document_chunks(self, doc_id: str, text_chunks: List[str]) -> bool:
        """Add text chunks for a document"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                chunk_data = [
                    (doc_id, i, chunk, len(chunk), f"{doc_id}_{i}")
                    for i, chunk in enumerate(text_chunks)
                ]
                
                cursor.executemany('''
                    INSERT INTO document_chunks 
                    (doc_id, chunk_index, chunk_text, chunk_length, embedding_id)
                    VALUES (?, ?, ?, ?, ?)
                ''', chunk_data)
                
                conn.commit()
                print(f"Added {len(text_chunks)} chunks for document {doc_id}")
                return True
                
        except Exception as e:
            print(f"Error adding chunks to SQLite: {e}")
            return False
    
    def get_document(self, doc_id: str) -> Optional[Dict]:
        """Get document information by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, file_name, file_path, upload_date, total_pages, 
                           title, author, subject, text_preview, status, metadata_json
                    FROM documents WHERE id = ?
                ''', (doc_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'file_name': row[1],
                        'file_path': row[2],
                        'upload_date': row[3],
                        'metadata': {
                            'total_pages': row[4],
                            'title': row[5],
                            'author': row[6],
                            'subject': row[7]
                        },
                        'text_preview': row[8],
                        'status': row[9],
                        'full_metadata': json.loads(row[10]) if row[10] else {}
                    }
                
                return None
                
        except Exception as e:
            print(f"Error getting document from SQLite: {e}")
            return None
    
    def list_documents(self) -> List[Dict]:
        """Get list of all documents"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT d.id, d.file_name, d.upload_date, d.total_pages, 
                           d.title, d.author, d.status, COUNT(c.id) as chunk_count
                    FROM documents d
                    LEFT JOIN document_chunks c ON d.id = c.doc_id
                    GROUP BY d.id
                    ORDER BY d.upload_date DESC
                ''')
                
                documents = []
                for row in cursor.fetchall():
                    documents.append({
                        'id': row[0],
                        'file_name': row[1],
                        'upload_date': row[2],
                        'metadata': {
                            'total_pages': row[3],
                            'title': row[4],
                            'author': row[5]
                        },
                        'status': row[6],
                        'chunk_count': row[7]
                    })
                
                return documents
                
        except Exception as e:
            print(f"Error listing documents from SQLite: {e}")
            return []
    
    def remove_document(self, doc_id: str) -> bool:
        """Remove a document and all its data"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get file path before deleting
                cursor.execute('SELECT file_path FROM documents WHERE id = ?', (doc_id,))
                row = cursor.fetchone()
                
                if row:
                    file_path = row[0]
                    
                    # Delete from database (cascading will handle chunks and chat history)
                    cursor.execute('DELETE FROM documents WHERE id = ?', (doc_id,))
                    
                    # Remove physical file
                    if file_path and os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                        except Exception as e:
                            print(f"Warning: Could not remove file {file_path}: {e}")
                    
                    # Remove vector index files if they exist
                    self._remove_vector_files(doc_id)
                    
                    conn.commit()
                    print(f"Removed document {doc_id}")
                    return True
                
                return False
                
        except Exception as e:
            print(f"Error removing document from SQLite: {e}")
            return False
    
    def get_document_chunks(self, doc_id: str) -> List[Tuple[str, Dict]]:
        """Get all chunks for a document"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT chunk_text, chunk_index, chunk_length, embedding_id
                    FROM document_chunks 
                    WHERE doc_id = ? 
                    ORDER BY chunk_index
                ''', (doc_id,))
                
                chunks = []
                for row in cursor.fetchall():
                    chunks.append((row[0], {
                        'chunk_index': row[1],
                        'chunk_length': row[2],
                        'embedding_id': row[3],
                        'doc_id': doc_id
                    }))
                
                return chunks
                
        except Exception as e:
            print(f"Error getting chunks from SQLite: {e}")
            return []
    
    def search_documents(self, query: str) -> List[Dict]:
        """Search documents by filename, title, author, or text content"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query_param = f"%{query.lower()}%"
                
                cursor.execute('''
                    SELECT DISTINCT d.id, d.file_name, d.upload_date, d.total_pages, 
                           d.title, d.author, d.status
                    FROM documents d
                    LEFT JOIN document_chunks c ON d.id = c.doc_id
                    WHERE LOWER(d.file_name) LIKE ? 
                       OR LOWER(d.title) LIKE ?
                       OR LOWER(d.author) LIKE ?
                       OR LOWER(d.text_preview) LIKE ?
                       OR LOWER(c.chunk_text) LIKE ?
                    ORDER BY d.upload_date DESC
                ''', (query_param, query_param, query_param, query_param, query_param))
                
                documents = []
                for row in cursor.fetchall():
                    documents.append({
                        'id': row[0],
                        'file_name': row[1],
                        'upload_date': row[2],
                        'metadata': {
                            'total_pages': row[3],
                            'title': row[4],
                            'author': row[5]
                        },
                        'status': row[6]
                    })
                
                return documents
                
        except Exception as e:
            print(f"Error searching documents in SQLite: {e}")
            return []
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get document stats
                cursor.execute('''
                    SELECT COUNT(*) as doc_count, 
                           SUM(total_pages) as total_pages,
                           MAX(upload_date) as latest_upload
                    FROM documents
                ''')
                doc_stats = cursor.fetchone()
                
                # Get chunk stats
                cursor.execute('SELECT COUNT(*) FROM document_chunks')
                chunk_count = cursor.fetchone()[0]
                
                return {
                    'total_documents': doc_stats[0] or 0,
                    'total_pages': doc_stats[1] or 0,
                    'total_chunks': chunk_count,
                    'average_pages': (doc_stats[1] / doc_stats[0]) if doc_stats[0] and doc_stats[1] else 0,
                    'latest_upload': doc_stats[2]
                }
                
        except Exception as e:
            print(f"Error getting stats from SQLite: {e}")
            return {}
    
    def _generate_doc_id(self, file_path: str) -> str:
        """Generate a unique document ID"""
        content = f"{file_path}_{datetime.now().isoformat()}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def _remove_vector_files(self, doc_id: str):
        """Remove FAISS vector files for a document"""
        try:
            index_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{doc_id}.faiss")
            metadata_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{doc_id}_metadata.pkl")
            
            for path in [index_path, metadata_path]:
                if os.path.exists(path):
                    os.remove(path)
        except Exception as e:
            print(f"Warning: Could not remove vector files for {doc_id}: {e}")

class SQLiteChatHistory:
    """Chat history management using SQLite"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def add_exchange(self, doc_id: str, question: str, answer: str, context_used: str = ""):
        """Add a chat exchange"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO chat_history (doc_id, question, answer, context_used, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    doc_id, question, answer, 
                    context_used[:500] + "..." if len(context_used) > 500 else context_used,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                
        except Exception as e:
            print(f"Error adding chat exchange to SQLite: {e}")
    
    def get_history(self, doc_id: str, limit: int = 10) -> List[Dict]:
        """Get chat history for a document"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT question, answer, context_used, timestamp
                    FROM chat_history 
                    WHERE doc_id = ? 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (doc_id, limit))
                
                history = []
                for row in cursor.fetchall():
                    history.append({
                        'question': row[0],
                        'answer': row[1],
                        'context_used': row[2],
                        'timestamp': row[3]
                    })
                
                return list(reversed(history))  # Return in chronological order
                
        except Exception as e:
            print(f"Error getting chat history from SQLite: {e}")
            return []
    
    def clear_history(self, doc_id: str):
        """Clear chat history for a document"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM chat_history WHERE doc_id = ?', (doc_id,))
                conn.commit()
                print(f"Cleared chat history for document {doc_id}")
                
        except Exception as e:
            print(f"Error clearing chat history from SQLite: {e}")

# Example usage
if __name__ == "__main__":
    # Test SQLite implementation
    db = SQLiteDocumentDatabase()
    
    # Test adding a document
    sample_metadata = {
        "total_pages": 5,
        "title": "Test Document",
        "author": "Test Author",
        "subject": "Testing"
    }
    
    doc_id = db.add_document("/path/to/test.pdf", sample_metadata, "This is a test document...")
    
    if doc_id:
        print(f"Document added with ID: {doc_id}")
        
        # Add some chunks
        sample_chunks = [
            "This is the first chunk of content.",
            "This is the second chunk with more information.",
            "The final chunk contains conclusions and summary."
        ]
        
        if db.add_document_chunks(doc_id, sample_chunks):
            print("Chunks added successfully")
            
            # Test retrieval
            doc = db.get_document(doc_id)
            print(f"Retrieved document: {doc['file_name']}")
            
            # Test chat history
            chat = SQLiteChatHistory(db.db_path)
            chat.add_exchange(doc_id, "What is this about?", "This is a test document.", "Sample context")
            
            history = chat.get_history(doc_id)
            print(f"Chat history: {len(history)} exchanges")
