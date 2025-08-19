import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import os
import re
from typing import List, Optional, Tuple
from config.settings import Settings

class PDFProcessor:
    """Handles PDF text extraction and OCR processing"""
    
    def __init__(self):
        self.settings = Settings()
        # Set Tesseract path
        pytesseract.pytesseract.tesseract_cmd = self.settings.get_tesseract_path()
    
    def extract_text_from_pdf(self, pdf_path: str, use_ocr: bool = False) -> Tuple[str, dict]:
        """
        Extract text from PDF file
        
        Args:
            pdf_path: Path to PDF file
            use_ocr: Whether to use OCR for scanned documents
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        try:
            doc = fitz.open(pdf_path)
            text_content = []
            metadata = {
                "total_pages": len(doc),
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
                "pages_with_text": 0,
                "pages_with_images": 0
            }
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Try to extract text directly
                page_text = page.get_text()
                
                # If no text found and OCR is enabled, try OCR
                if (not page_text.strip() or len(page_text.strip()) < 50) and use_ocr:
                    page_text = self._ocr_page(page)
                    metadata["pages_with_images"] += 1
                else:
                    if page_text.strip():
                        metadata["pages_with_text"] += 1
                
                if page_text.strip():
                    text_content.append(f"--- Page {page_num + 1} ---\n{page_text}")
            
            doc.close()
            
            full_text = "\n\n".join(text_content)
            return self._clean_text(full_text), metadata
            
        except Exception as e:
            raise Exception(f"Error processing PDF: {str(e)}")
    
    def _ocr_page(self, page) -> str:
        """Extract text from page using OCR"""
        try:
            # Get page as image
            mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR quality
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            
            # Convert to PIL Image
            image = Image.open(io.BytesIO(img_data))
            
            # Perform OCR
            text = pytesseract.image_to_string(
                image, 
                lang="+".join(self.settings.OCR_LANGUAGES),
                config='--psm 6'  # Uniform block of text
            )
            
            return text
            
        except Exception as e:
            print(f"OCR failed for page: {str(e)}")
            return ""
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        
        # Remove page headers/footers (basic)
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            # Skip very short lines that might be headers/footers
            if len(line) > 3:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks for better retrieval"""
        chunks = []
        chunk_size = self.settings.CHUNK_SIZE
        overlap = self.settings.CHUNK_OVERLAP
        
        print(f"Chunking text: {len(text)} characters with chunk_size={chunk_size}")
        
        # If text is shorter than chunk size, still create it as one chunk
        if len(text) <= chunk_size:
            if text.strip():
                chunks.append(text.strip())
                print(f"Text fits in single chunk: {len(text)} chars")
            return chunks
        
        # Try to split by sentences first for better semantic chunks
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        current_chunk = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            # If adding this sentence would exceed chunk size
            if len(current_chunk) + len(sentence) + 1 > chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                # Start new chunk with overlap
                overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                current_chunk = overlap_text + " " + sentence
            else:
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
        
        # Add the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        # If no sentences were found, fall back to paragraph splitting
        if not chunks:
            paragraphs = text.split('\n\n')
            current_chunk = ""
            
            for paragraph in paragraphs:
                paragraph = paragraph.strip()
                if not paragraph:
                    continue
                    
                # If adding this paragraph would exceed chunk size
                if len(current_chunk) + len(paragraph) > chunk_size and current_chunk:
                    chunks.append(current_chunk.strip())
                    # Start new chunk with overlap
                    overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                    current_chunk = overlap_text + "\n\n" + paragraph
                else:
                    if current_chunk:
                        current_chunk += "\n\n" + paragraph
                    else:
                        current_chunk = paragraph
            
            # Add the last chunk
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
        
        # If still no chunks, split by character count as last resort
        if not chunks and text.strip():
            for i in range(0, len(text), chunk_size - overlap):
                chunk = text[i:i + chunk_size]
                if chunk.strip():
                    chunks.append(chunk.strip())
        
        print(f"Created {len(chunks)} chunks from {len(text)} characters")
        for i, chunk in enumerate(chunks):
            print(f"  Chunk {i+1}: {len(chunk)} chars")
        
        return chunks
    
    def validate_pdf(self, pdf_path: str) -> bool:
        """Validate if file is a proper PDF and within size limits"""
        try:
            # Check file size
            file_size_mb = os.path.getsize(pdf_path) / (1024 * 1024)
            if file_size_mb > self.settings.MAX_FILE_SIZE_MB:
                raise Exception(f"File too large: {file_size_mb:.1f}MB (max: {self.settings.MAX_FILE_SIZE_MB}MB)")
            
            # Try to open with PyMuPDF
            doc = fitz.open(pdf_path)
            page_count = len(doc)
            doc.close()
            
            if page_count == 0:
                raise Exception("PDF has no pages")
            
            return True
            
        except Exception as e:
            raise Exception(f"Invalid PDF file: {str(e)}")

# Example usage and testing
if __name__ == "__main__":
    processor = PDFProcessor()
    
    # Test with a sample PDF
    try:
        text, metadata = processor.extract_text_from_pdf("sample.pdf", use_ocr=True)
        chunks = processor.chunk_text(text)
        
        print(f"Extracted {len(text)} characters")
        print(f"Metadata: {metadata}")
        print(f"Created {len(chunks)} chunks")
        print(f"First chunk: {chunks[0][:200]}...")
        
    except Exception as e:
        print(f"Error: {e}")
