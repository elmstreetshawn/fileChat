import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import pickle
import os
from typing import List, Tuple, Optional
from config.settings import Settings

class EmbeddingManager:
    """Handles text embeddings and vector similarity search"""
    
    def __init__(self):
        self.settings = Settings()
        self.model = None
        self.index = None
        self.text_chunks = []
        self.metadata = []
        
    def load_embedding_model(self) -> bool:
        """Load the sentence transformer model"""
        try:
            print("Loading embedding model...")
            model_path = os.path.join(self.settings.MODELS_DIR, "embeddings")
            
            # Try to load from local cache first
            if os.path.exists(model_path):
                self.model = SentenceTransformer(model_path)
                print("Loaded embedding model from cache")
            else:
                # Download and cache the model
                self.model = SentenceTransformer(self.settings.EMBEDDING_MODEL_NAME)
                self.model.save(model_path)
                print(f"Downloaded and cached embedding model: {self.settings.EMBEDDING_MODEL_NAME}")
            
            return True
            
        except Exception as e:
            print(f"Error loading embedding model: {e}")
            return False
    
    def create_embeddings(self, text_chunks: List[str], document_metadata: dict = None) -> bool:
        """Create embeddings for text chunks and build FAISS index"""
        try:
            if self.model is None:
                if not self.load_embedding_model():
                    return False
            
            print(f"Creating embeddings for {len(text_chunks)} chunks...")
            
            # Generate embeddings
            embeddings = self.model.encode(text_chunks, show_progress_bar=True)
            
            # Create FAISS index
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
            
            # Normalize embeddings for cosine similarity
            faiss.normalize_L2(embeddings)
            
            # Add to index
            self.index.add(embeddings.astype('float32'))
            
            # Store text chunks and metadata
            self.text_chunks = text_chunks
            self.metadata = [
                {
                    "chunk_id": i,
                    "text": chunk,
                    "document_metadata": document_metadata or {},
                    "chunk_length": len(chunk)
                }
                for i, chunk in enumerate(text_chunks)
            ]
            
            print(f"Created embeddings and FAISS index with {len(text_chunks)} vectors")
            return True
            
        except Exception as e:
            print(f"Error creating embeddings: {e}")
            return False
    
    def search_similar(self, query: str, top_k: int = None) -> List[Tuple[str, float, dict]]:
        """Search for similar text chunks using semantic similarity"""
        try:
            if self.model is None or self.index is None:
                return []
            
            if top_k is None:
                top_k = self.settings.TOP_K_RESULTS
            
            # Generate query embedding
            query_embedding = self.model.encode([query])
            faiss.normalize_L2(query_embedding)
            
            # Search
            scores, indices = self.index.search(query_embedding.astype('float32'), top_k)
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.text_chunks) and score >= self.settings.SIMILARITY_THRESHOLD:
                    results.append((
                        self.text_chunks[idx],
                        float(score),
                        self.metadata[idx]
                    ))
            
            return results
            
        except Exception as e:
            print(f"Error searching similar chunks: {e}")
            return []
    
    def save_index(self, filename: str = "document_index") -> bool:
        """Save the FAISS index and metadata to disk"""
        try:
            if self.index is None:
                return False
            
            index_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{filename}.faiss")
            metadata_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{filename}_metadata.pkl")
            
            # Save FAISS index
            faiss.write_index(self.index, index_path)
            
            # Save metadata and text chunks
            with open(metadata_path, 'wb') as f:
                pickle.dump({
                    'text_chunks': self.text_chunks,
                    'metadata': self.metadata
                }, f)
            
            print(f"Saved index to {index_path}")
            return True
            
        except Exception as e:
            print(f"Error saving index: {e}")
            return False
    
    def load_index(self, filename: str = "document_index") -> bool:
        """Load a previously saved FAISS index and metadata"""
        try:
            index_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{filename}.faiss")
            metadata_path = os.path.join(self.settings.VECTOR_DB_DIR, f"{filename}_metadata.pkl")
            
            if not os.path.exists(index_path) or not os.path.exists(metadata_path):
                return False
            
            # Load FAISS index
            self.index = faiss.read_index(index_path)
            
            # Load metadata and text chunks
            with open(metadata_path, 'rb') as f:
                data = pickle.load(f)
                self.text_chunks = data['text_chunks']
                self.metadata = data['metadata']
            
            print(f"Loaded index from {index_path}")
            return True
            
        except Exception as e:
            print(f"Error loading index: {e}")
            return False
    
    def get_context_for_query(self, query: str, max_context_length: int = 2000) -> str:
        """Get relevant context for a query, combining multiple chunks if needed"""
        similar_chunks = self.search_similar(query)
        
        if not similar_chunks:
            return ""
        
        # Combine chunks until we reach max context length
        context_parts = []
        current_length = 0
        
        for chunk_text, score, metadata in similar_chunks:
            if current_length + len(chunk_text) > max_context_length:
                # Add partial chunk if it fits
                remaining_space = max_context_length - current_length
                if remaining_space > 100:  # Only add if meaningful amount of space left
                    context_parts.append(chunk_text[:remaining_space] + "...")
                break
            
            context_parts.append(chunk_text)
            current_length += len(chunk_text)
        
        return "\n\n".join(context_parts)
    
    def clear_index(self):
        """Clear the current index and data"""
        self.index = None
        self.text_chunks = []
        self.metadata = []

# Example usage
if __name__ == "__main__":
    # Test the embedding manager
    embedding_manager = EmbeddingManager()
    
    # Sample text chunks
    sample_chunks = [
        "Machine learning is a subset of artificial intelligence.",
        "Neural networks are inspired by the human brain.",
        "Deep learning uses multiple layers to learn complex patterns.",
        "Natural language processing helps computers understand text."
    ]
    
    # Create embeddings
    if embedding_manager.create_embeddings(sample_chunks):
        # Test search
        results = embedding_manager.search_similar("What is AI?")
        for text, score, metadata in results:
            print(f"Score: {score:.3f} - {text[:100]}...")
    
    print("Embedding manager test completed")
