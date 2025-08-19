import os
import json
from typing import List, Dict, Optional
from datetime import datetime
from config.settings import Settings

class DocumentDatabase:
    """Manages document storage and retrieval"""
    
    def __init__(self):
        self.settings = Settings()
        self.db_file = os.path.join(self.settings.VECTOR_DB_DIR, "documents.json")
        self.documents = self._load_documents()
    
    def _load_documents(self) -> Dict:
        """Load document metadata from JSON file"""
        try:
            if os.path.exists(self.db_file):
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"Error loading document database: {e}")
            return {}
    
    def _save_documents(self) -> bool:
        """Save document metadata to JSON file"""
        try:
            os.makedirs(os.path.dirname(self.db_file), exist_ok=True)
            with open(self.db_file, 'w', encoding='utf-8') as f:
                json.dump(self.documents, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving document database: {e}")
            return False
    
    def add_document(self, file_path: str, metadata: Dict, text_preview: str = "") -> str:
        """Add a new document to the database"""
        doc_id = self._generate_doc_id(file_path)
        
        document_info = {
            "id": doc_id,
            "file_path": file_path,
            "file_name": os.path.basename(file_path),
            "upload_date": datetime.now().isoformat(),
            "metadata": metadata,
            "text_preview": text_preview[:500] + "..." if len(text_preview) > 500 else text_preview,
            "status": "processed"
        }
        
        self.documents[doc_id] = document_info
        self._save_documents()
        
        return doc_id
    
    def get_document(self, doc_id: str) -> Optional[Dict]:
        """Get document information by ID"""
        return self.documents.get(doc_id)
    
    def list_documents(self) -> List[Dict]:
        """Get list of all documents"""
        return list(self.documents.values())
    
    def remove_document(self, doc_id: str) -> bool:
        """Remove a document from the database"""
        if doc_id in self.documents:
            # Remove associated files
            doc_info = self.documents[doc_id]
            file_path = doc_info.get("file_path")
            
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Warning: Could not remove file {file_path}: {e}")
            
            # Remove from database
            del self.documents[doc_id]
            self._save_documents()
            
            # Remove associated vector index
            self._remove_vector_index(doc_id)
            
            return True
        return False
    
    def _remove_vector_index(self, doc_id: str):
        """Remove vector index files for a document"""
        try:
            index_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{doc_id}.faiss")
            metadata_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{doc_id}_metadata.pkl")
            
            for path in [index_path, metadata_path]:
                if os.path.exists(path):
                    os.remove(path)
        except Exception as e:
            print(f"Warning: Could not remove vector index for {doc_id}: {e}")
    
    def _generate_doc_id(self, file_path: str) -> str:
        """Generate a unique document ID"""
        import hashlib
        
        # Use file path and current timestamp to create unique ID
        content = f"{file_path}_{datetime.now().isoformat()}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def get_document_stats(self) -> Dict:
        """Get statistics about stored documents"""
        if not self.documents:
            return {
                "total_documents": 0,
                "total_pages": 0,
                "average_pages": 0,
                "latest_upload": None
            }
        
        total_pages = sum(
            doc.get("metadata", {}).get("total_pages", 0) 
            for doc in self.documents.values()
        )
        
        latest_upload = max(
            doc.get("upload_date", "") 
            for doc in self.documents.values()
        )
        
        return {
            "total_documents": len(self.documents),
            "total_pages": total_pages,
            "average_pages": total_pages / len(self.documents) if self.documents else 0,
            "latest_upload": latest_upload
        }
    
    def search_documents(self, query: str) -> List[Dict]:
        """Search documents by filename or text preview"""
        query_lower = query.lower()
        results = []
        
        for doc in self.documents.values():
            # Search in filename
            if query_lower in doc.get("file_name", "").lower():
                results.append(doc)
                continue
            
            # Search in text preview
            if query_lower in doc.get("text_preview", "").lower():
                results.append(doc)
                continue
            
            # Search in metadata
            metadata = doc.get("metadata", {})
            for key, value in metadata.items():
                if isinstance(value, str) and query_lower in value.lower():
                    results.append(doc)
                    break
        
        return results

class ChatHistory:
    """Manages conversation history"""
    
    def __init__(self, max_history: int = 50):
        self.max_history = max_history
        self.conversations = {}  # doc_id -> conversation history
    
    def add_exchange(self, doc_id: str, question: str, answer: str, context_used: str = ""):
        """Add a question-answer exchange to history"""
        if doc_id not in self.conversations:
            self.conversations[doc_id] = []
        
        exchange = {
            "timestamp": datetime.now().isoformat(),
            "question": question,
            "answer": answer,
            "context_used": context_used[:200] + "..." if len(context_used) > 200 else context_used
        }
        
        self.conversations[doc_id].append(exchange)
        
        # Keep only recent exchanges
        if len(self.conversations[doc_id]) > self.max_history:
            self.conversations[doc_id] = self.conversations[doc_id][-self.max_history:]
    
    def get_history(self, doc_id: str, limit: int = 10) -> List[Dict]:
        """Get conversation history for a document"""
        return self.conversations.get(doc_id, [])[-limit:]
    
    def get_conversation_context(self, doc_id: str, limit: int = 4) -> List[str]:
        """Get recent conversation turns for context"""
        history = self.get_history(doc_id, limit * 2)  # Get more to extract turns
        context = []
        
        for exchange in history[-limit:]:
            context.extend([exchange["question"], exchange["answer"]])
        
        return context
    
    def clear_history(self, doc_id: str):
        """Clear conversation history for a document"""
        if doc_id in self.conversations:
            del self.conversations[doc_id]

# Example usage
if __name__ == "__main__":
    # Test document database
    db = DocumentDatabase()
    
    # Add a sample document
    sample_metadata = {
        "total_pages": 10,
        "title": "Sample Document",
        "author": "Test Author"
    }
    
    doc_id = db.add_document("/path/to/sample.pdf", sample_metadata, "This is a sample document...")
    print(f"Added document with ID: {doc_id}")
    
    # Test retrieval
    doc = db.get_document(doc_id)
    print(f"Retrieved document: {doc['file_name']}")
    
    # Test chat history
    chat = ChatHistory()
    chat.add_exchange(doc_id, "What is this about?", "This is a sample document.", "Sample context")
    
    history = chat.get_history(doc_id)
    print(f"Chat history: {len(history)} exchanges")
