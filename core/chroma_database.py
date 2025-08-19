import chromadb
from chromadb.config import Settings as ChromaSettings
import os
import warnings
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from config.settings import Settings

# Suppress ChromaDB telemetry warnings
warnings.filterwarnings("ignore", category=UserWarning, module="chromadb")
os.environ["ANONYMIZED_TELEMETRY"] = "False"

class ChromaDocumentDatabase:
    """Unified document and embedding storage using ChromaDB"""
    
    def __init__(self):
        self.settings = Settings()
        self.client = None
        self.collection = None
        self._initialize_chromadb()
    
    def _initialize_chromadb(self):
        """Initialize ChromaDB client and collection"""
        try:
            # Create ChromaDB client with persistent storage
            chroma_path = os.path.join(self.settings.VECTOR_DB_DIR, "chroma_db")
            os.makedirs(chroma_path, exist_ok=True)
            
            # Suppress telemetry errors during client creation
            import sys
            import io
            old_stderr = sys.stderr
            sys.stderr = io.StringIO()
            
            try:
                self.client = chromadb.PersistentClient(
                    path=chroma_path,
                    settings=ChromaSettings(
                        anonymized_telemetry=False,
                        allow_reset=True,
                        chroma_client_auth_provider=None,
                        chroma_client_auth_credentials=None
                    )
                )
            finally:
                sys.stderr = old_stderr
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name="pdf_documents",
                metadata={"description": "PDF document chunks with embeddings"}
            )
            
            print(f"ChromaDB initialized with {self.collection.count()} existing documents")
            
        except Exception as e:
            print(f"Error initializing ChromaDB: {e}")
            raise
    
    def add_document(self, doc_id: str, text_chunks: List[str], metadata: Dict, 
                    document_metadata: Dict) -> bool:
        """Add document chunks to ChromaDB with embeddings"""
        try:
            # Prepare data for ChromaDB
            chunk_ids = [f"{doc_id}_{i}" for i in range(len(text_chunks))]
            
            # Prepare metadata for each chunk
            chunk_metadata = []
            for i, chunk in enumerate(text_chunks):
                chunk_meta = {
                    "doc_id": doc_id,
                    "chunk_index": i,
                    "chunk_length": len(chunk),
                    "upload_date": datetime.now().isoformat(),
                    "file_name": document_metadata.get("file_name", ""),
                    "total_pages": document_metadata.get("total_pages", 0),
                    "title": document_metadata.get("title", ""),
                    "author": document_metadata.get("author", "")
                }
                chunk_metadata.append(chunk_meta)
            
            # Add to ChromaDB (it will automatically generate embeddings)
            self.collection.add(
                ids=chunk_ids,
                documents=text_chunks,
                metadatas=chunk_metadata
            )
            
            print(f"Added {len(text_chunks)} chunks for document {doc_id}")
            return True
            
        except Exception as e:
            print(f"Error adding document to ChromaDB: {e}")
            return False
    
    def search_similar(self, query: str, doc_id: Optional[str] = None, 
                      top_k: int = 5) -> List[Tuple[str, float, Dict]]:
        """Search for similar chunks using semantic similarity"""
        try:
            # Prepare where clause for filtering by document
            where_clause = None
            if doc_id:
                where_clause = {"doc_id": doc_id}
                
                # Check how many chunks exist for this document to avoid requesting more than available
                doc_results = self.collection.get(
                    where=where_clause
                )
                available_chunks = len(doc_results['ids']) if doc_results.get('ids') else 0
                top_k = min(top_k, max(1, available_chunks))  # At least 1, but not more than available
            
            # Search
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where_clause
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0],
                    results['metadatas'][0], 
                    results['distances'][0]
                )):
                    # Convert distance to similarity score (ChromaDB uses cosine distance)
                    similarity = 1 - distance
                    formatted_results.append((doc, similarity, metadata))
            
            return formatted_results
            
        except Exception as e:
            print(f"Error searching ChromaDB: {e}")
            return []
    
    def get_document_chunks(self, doc_id: str) -> List[Tuple[str, Dict]]:
        """Get all chunks for a specific document"""
        try:
            results = self.collection.get(
                where={"doc_id": doc_id},
                include=["documents", "metadatas"]
            )
            
            chunks = []
            if results['documents']:
                for doc, metadata in zip(results['documents'], results['metadatas']):
                    chunks.append((doc, metadata))
            
            return chunks
            
        except Exception as e:
            print(f"Error getting document chunks: {e}")
            return []
    
    def list_documents(self) -> List[Dict]:
        """Get list of all unique documents"""
        try:
            # Get all metadata
            results = self.collection.get(include=["metadatas"])
            
            # Group by doc_id to get unique documents
            documents = {}
            for metadata in results['metadatas']:
                doc_id = metadata['doc_id']
                if doc_id not in documents:
                    documents[doc_id] = {
                        "id": doc_id,
                        "file_name": metadata.get('file_name', ''),
                        "upload_date": metadata.get('upload_date', ''),
                        "total_pages": metadata.get('total_pages', 0),
                        "title": metadata.get('title', ''),
                        "author": metadata.get('author', ''),
                        "chunk_count": 0
                    }
                documents[doc_id]["chunk_count"] += 1
            
            return list(documents.values())
            
        except Exception as e:
            print(f"Error listing documents: {e}")
            return []
    
    def remove_document(self, doc_id: str) -> bool:
        """Remove a document and all its chunks"""
        try:
            # Get all chunk IDs for this document
            results = self.collection.get(
                where={"doc_id": doc_id}
            )
            
            if results['ids']:
                # Delete all chunks
                self.collection.delete(ids=results['ids'])
                print(f"Removed document {doc_id} with {len(results['ids'])} chunks")
                return True
            else:
                print(f"Document {doc_id} not found")
                return False
                
        except Exception as e:
            print(f"Error removing document: {e}")
            return False
    
    def get_context_for_query(self, query: str, doc_id: str = None, 
                             max_context_length: int = 2000) -> str:
        """Get relevant context for a query, combining multiple chunks"""
        similar_chunks = self.search_similar(query, doc_id)
        
        if not similar_chunks:
            return ""
        
        # Combine chunks until we reach max context length
        context_parts = []
        current_length = 0
        
        for chunk_text, score, metadata in similar_chunks:
            if current_length + len(chunk_text) > max_context_length:
                # Add partial chunk if it fits
                remaining_space = max_context_length - current_length
                if remaining_space > 100:
                    context_parts.append(chunk_text[:remaining_space] + "...")
                break
            
            context_parts.append(chunk_text)
            current_length += len(chunk_text)
        
        return "\n\n".join(context_parts)
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        try:
            total_chunks = self.collection.count()
            documents = self.list_documents()
            
            return {
                "total_documents": len(documents),
                "total_chunks": total_chunks,
                "average_chunks_per_doc": total_chunks / len(documents) if documents else 0,
                "latest_upload": max([doc['upload_date'] for doc in documents], default=None)
            }
            
        except Exception as e:
            print(f"Error getting stats: {e}")
            return {}
    
    def reset_database(self):
        """Clear all data (useful for testing)"""
        try:
            self.client.delete_collection("pdf_documents")
            self.collection = self.client.create_collection("pdf_documents")
            print("Database reset successfully")
        except Exception as e:
            print(f"Error resetting database: {e}")

# Chat history can still use simple JSON or we can extend ChromaDB
class ChromaChatHistory:
    """Chat history using ChromaDB"""
    
    def __init__(self, chroma_client):
        self.client = chroma_client
        self.collection = self.client.get_or_create_collection(
            name="chat_history",
            metadata={"description": "Chat conversation history"}
        )
    
    def add_exchange(self, doc_id: str, question: str, answer: str, context_used: str = ""):
        """Add a chat exchange"""
        exchange_id = f"{doc_id}_{datetime.now().timestamp()}"
        
        # Store as a document with the question as the main text
        self.collection.add(
            ids=[exchange_id],
            documents=[question],
            metadatas=[{
                "doc_id": doc_id,
                "question": question,
                "answer": answer,
                "context_used": context_used[:200] + "..." if len(context_used) > 200 else context_used,
                "timestamp": datetime.now().isoformat()
            }]
        )
    
    def get_history(self, doc_id: str, limit: int = 10) -> List[Dict]:
        """Get chat history for a document"""
        results = self.collection.get(
            where={"doc_id": doc_id},
            include=["metadatas"]
        )
        
        if results['metadatas']:
            # Sort by timestamp and return latest
            history = sorted(results['metadatas'], 
                           key=lambda x: x['timestamp'], reverse=True)
            return history[:limit]
        
        return []

# Example usage
if __name__ == "__main__":
    # Test ChromaDB implementation
    db = ChromaDocumentDatabase()
    
    # Test adding a document
    sample_chunks = [
        "This is the first chunk of the document.",
        "This is the second chunk with more information.",
        "The final chunk contains conclusions."
    ]
    
    sample_metadata = {
        "file_name": "test.pdf",
        "total_pages": 3,
        "title": "Test Document",
        "author": "Test Author"
    }
    
    doc_id = "test_doc_123"
    if db.add_document(doc_id, sample_chunks, {}, sample_metadata):
        print("Document added successfully")
        
        # Test search
        results = db.search_similar("information", doc_id)
        print(f"Search results: {len(results)}")
        
        # Test listing
        docs = db.list_documents()
        print(f"Total documents: {len(docs)}")
