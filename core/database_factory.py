"""
Database factory for switching between different storage backends
"""

import os
from typing import Union, Any
from config.settings import Settings

def create_database() -> Any:
    """
    Factory function to create the appropriate database instance based on settings
    """
    settings = Settings()
    db_type = settings.DATABASE_TYPE.lower()
    
    if db_type == "chromadb":
        try:
            from core.chroma_database import ChromaDocumentDatabase
            return ChromaDocumentDatabase()
        except ImportError:
            print("ChromaDB not available, falling back to SQLite")
            from core.sqlite_database import SQLiteDocumentDatabase
            return SQLiteDocumentDatabase()
    
    elif db_type == "sqlite":
        from core.sqlite_database import SQLiteDocumentDatabase
        return SQLiteDocumentDatabase()
    
    elif db_type == "faiss":
        # Original FAISS + JSON implementation
        from core.database import DocumentDatabase
        return DocumentDatabase()
    
    else:
        print(f"Unknown database type '{db_type}', using SQLite as default")
        from core.sqlite_database import SQLiteDocumentDatabase
        return SQLiteDocumentDatabase()

def create_chat_history() -> Any:
    """
    Factory function to create the appropriate chat history instance
    """
    settings = Settings()
    db_type = settings.DATABASE_TYPE.lower()
    
    if db_type == "chromadb":
        try:
            import chromadb
            from core.chroma_database import ChromaChatHistory
            
            # Create client for chat history
            chroma_path = os.path.join(settings.VECTOR_DB_DIR, "chroma_db")
            client = chromadb.PersistentClient(path=chroma_path)
            return ChromaChatHistory(client)
        except ImportError:
            print("ChromaDB not available for chat history, using SQLite")
            from core.sqlite_database import SQLiteChatHistory
            db_path = os.path.join(settings.VECTOR_DB_DIR, "documents.db")
            return SQLiteChatHistory(db_path)
    
    elif db_type == "sqlite":
        from core.sqlite_database import SQLiteChatHistory
        db_path = os.path.join(settings.VECTOR_DB_DIR, "documents.db")
        return SQLiteChatHistory(db_path)
    
    else:
        # Original in-memory chat history
        from core.database import ChatHistory
        return ChatHistory()

# Utility functions for database management
def get_database_info() -> dict:
    """Get information about the current database configuration"""
    settings = Settings()
    
    info = {
        "database_type": settings.DATABASE_TYPE,
        "vector_db_dir": settings.VECTOR_DB_DIR,
        "features": {}
    }
    
    if settings.DATABASE_TYPE.lower() == "chromadb":
        info["features"] = {
            "automatic_embeddings": True,
            "semantic_search": True,
            "persistence": True,
            "scalability": "High",
            "setup_complexity": "Medium"
        }
    elif settings.DATABASE_TYPE.lower() == "sqlite":
        info["features"] = {
            "automatic_embeddings": False,
            "semantic_search": False,
            "persistence": True,
            "scalability": "Medium",
            "setup_complexity": "Low"
        }
    elif settings.DATABASE_TYPE.lower() == "faiss":
        info["features"] = {
            "automatic_embeddings": False,
            "semantic_search": True,
            "persistence": True,
            "scalability": "High",
            "setup_complexity": "Medium"
        }
    
    return info

def migrate_database(from_type: str, to_type: str) -> bool:
    """
    Migrate data from one database type to another
    Note: This is a basic implementation - you might want to extend it
    """
    try:
        print(f"Migrating from {from_type} to {to_type}...")
        
        # Create source database
        old_settings = Settings()
        old_settings.DATABASE_TYPE = from_type
        
        if from_type == "sqlite":
            from core.sqlite_database import SQLiteDocumentDatabase
            source_db = SQLiteDocumentDatabase()
        elif from_type == "faiss":
            from core.database import DocumentDatabase
            source_db = DocumentDatabase()
        else:
            print(f"Migration from {from_type} not supported yet")
            return False
        
        # Create target database
        new_settings = Settings()
        new_settings.DATABASE_TYPE = to_type
        
        if to_type == "chromadb":
            from core.chroma_database import ChromaDocumentDatabase
            target_db = ChromaDocumentDatabase()
        elif to_type == "sqlite":
            from core.sqlite_database import SQLiteDocumentDatabase
            target_db = SQLiteDocumentDatabase()
        else:
            print(f"Migration to {to_type} not supported yet")
            return False
        
        # Get all documents from source
        documents = source_db.list_documents()
        
        for doc in documents:
            print(f"Migrating document: {doc['file_name']}")
            
            # Get document chunks if available
            if hasattr(source_db, 'get_document_chunks'):
                chunks = source_db.get_document_chunks(doc['id'])
                chunk_texts = [chunk[0] for chunk in chunks]
            else:
                # For basic document database, we'd need to re-process the PDF
                print(f"Warning: Cannot get chunks for {doc['file_name']}, skipping")
                continue
            
            # Add to target database
            if hasattr(target_db, 'add_document') and len(chunk_texts) > 0:
                if to_type == "chromadb":
                    target_db.add_document(doc['id'], chunk_texts, {}, doc['metadata'])
                elif to_type == "sqlite":
                    new_doc_id = target_db.add_document(doc['file_path'], doc['metadata'], doc.get('text_preview', ''))
                    target_db.add_document_chunks(new_doc_id, chunk_texts)
        
        print(f"Migration completed: {len(documents)} documents migrated")
        return True
        
    except Exception as e:
        print(f"Migration failed: {e}")
        return False

# Database comparison and recommendations
def get_database_recommendation() -> dict:
    """Get database recommendation based on use case"""
    return {
        "chromadb": {
            "best_for": "Production use, automatic embeddings, ease of use",
            "pros": [
                "Automatic embedding generation",
                "Built-in semantic search",
                "Easy to use API",
                "Good performance",
                "Persistent storage"
            ],
            "cons": [
                "Additional dependency",
                "Slightly larger memory footprint",
                "Requires ChromaDB installation"
            ],
            "recommended_when": "You want the simplest setup with best features"
        },
        "sqlite": {
            "best_for": "Lightweight deployments, custom control, minimal dependencies",
            "pros": [
                "Built into Python (no extra dependencies)",
                "Very lightweight",
                "Full SQL capabilities",
                "Excellent for metadata management",
                "Fast text search"
            ],
            "cons": [
                "No automatic embeddings",
                "Need separate vector search (FAISS)",
                "More complex setup for semantic search"
            ],
            "recommended_when": "You want minimal dependencies and don't mind managing embeddings separately"
        },
        "faiss": {
            "best_for": "High-performance vector search, large datasets",
            "pros": [
                "Excellent vector search performance",
                "Handles large datasets well",
                "Memory efficient",
                "Proven in production"
            ],
            "cons": [
                "No built-in metadata management",
                "Requires separate document storage",
                "More complex setup"
            ],
            "recommended_when": "You have large datasets and need maximum search performance"
        }
    }

if __name__ == "__main__":
    # Test database factory
    print("Testing database factory...")
    
    # Get database info
    info = get_database_info()
    print(f"Current database: {info}")
    
    # Get recommendations
    recommendations = get_database_recommendation()
    print("\nDatabase recommendations:")
    for db_type, details in recommendations.items():
        print(f"\n{db_type.upper()}:")
        print(f"  Best for: {details['best_for']}")
        print(f"  Recommended when: {details['recommended_when']}")
    
    # Try to create database
    try:
        db = create_database()
        chat = create_chat_history()
        print(f"\nSuccessfully created database: {type(db).__name__}")
        print(f"Successfully created chat history: {type(chat).__name__}")
    except Exception as e:
        print(f"Error creating database: {e}")
