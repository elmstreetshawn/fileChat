#!/usr/bin/env python3
"""
Debug script to test PDF processing and chunking
"""

import sys
sys.path.append('.')

from core.pdf_processor import PDFProcessor
from config.settings import Settings

def test_chunking():
    processor = PDFProcessor()
    settings = Settings()
    
    # Test with sample text
    test_text = """This is a test document. This is paragraph one with some content that should be long enough to create multiple chunks when processed.

This is paragraph two. It contains additional information that should be processed into the vector database for retrieval purposes.

This is paragraph three with even more content. The chunking algorithm should split this text appropriately to ensure good retrieval performance.

This is paragraph four. We need enough content to test the chunking behavior properly.

This is paragraph five with more content to test chunking."""
    
    print(f"Original text length: {len(test_text)} characters")
    print(f"Chunk size setting: {settings.CHUNK_SIZE}")
    print(f"Chunk overlap setting: {settings.CHUNK_OVERLAP}")
    print()
    
    chunks = processor.chunk_text(test_text)
    
    print(f"Number of chunks created: {len(chunks)}")
    print()
    
    for i, chunk in enumerate(chunks):
        print(f"Chunk {i+1} (length: {len(chunk)}):")
        print(f"'{chunk[:100]}...'")
        print()

if __name__ == "__main__":
    test_chunking()
