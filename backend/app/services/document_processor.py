import os
import re
from typing import List, Dict, Any, Tuple
from app.config.settings import settings
from app.utils.logger import logger
from app.core.exceptions import DocumentProcessingError

class DocumentProcessor:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from PDF by page using PyMuPDF.
        Returns a list of dicts: [{"page": 1, "text": "..."}]
        """
        pages = []
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text("text")
                cleaned = DocumentProcessor.clean_text(text)
                if cleaned:
                    pages.append({
                        "page": page_num + 1,
                        "text": cleaned
                    })
            doc.close()
        except ImportError:
            logger.warning("PyMuPDF not installed, attempting fallback extraction.")
            # Basic fallback for PDF if fitz not installed
            with open(file_path, "rb") as f:
                raw_bytes = f.read()
                # Extract ASCII/UTF-8 readable chunks
                text = re.sub(rb"[^\x20-\x7E\n\r\t]", b" ", raw_bytes).decode("latin-1", errors="ignore")
                cleaned = DocumentProcessor.clean_text(text)
                pages.append({"page": 1, "text": cleaned})
        except Exception as e:
            logger.error(f"Error extracting PDF text from {file_path}: {e}")
            raise DocumentProcessingError(f"Could not read PDF: {str(e)}")

        return pages

    @staticmethod
    def extract_text_from_docx(file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from DOCX using python-docx.
        """
        try:
            import docx
            doc = docx.Document(file_path)
            full_text = []
            for para in doc.paragraphs:
                cleaned = DocumentProcessor.clean_text(para.text)
                if cleaned:
                    full_text.append(cleaned)
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(DocumentProcessor.clean_text(cell.text) for cell in row.cells)
                    if row_text.strip():
                        full_text.append(row_text)

            combined = "\n\n".join(full_text)
            return [{"page": 1, "text": combined}]
        except Exception as e:
            logger.error(f"Error extracting DOCX text from {file_path}: {e}")
            raise DocumentProcessingError(f"Could not read DOCX: {str(e)}")

    @staticmethod
    def extract_text_from_txt(file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from plain text files.
        """
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            cleaned = DocumentProcessor.clean_text(content)
            return [{"page": 1, "text": cleaned}]
        except Exception as e:
            logger.error(f"Error reading TXT {file_path}: {e}")
            raise DocumentProcessingError(f"Could not read TXT: {str(e)}")

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Cleans extracted text: removes null bytes, normalizes whitespace and line breaks.
        """
        if not text:
            return ""
        text = text.replace("\x00", "")
        # Normalize multiple carriage returns and line feeds
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"\r", "\n", text)
        # Normalize spaces
        text = re.sub(r"[ \t]+", " ", text)
        # Normalize excess newlines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def chunk_document(
        pages: List[Dict[str, Any]],
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[Dict[str, Any]]:
        """
        Chunks text with specified token/character size and overlap.
        Preserves page number and metadata.
        Returns list of chunks:
        [{ "chunk_index": 0, "text": "...", "page_number": 1, "metadata": {...} }]
        """
        chunks = []
        global_index = 0

        for page_data in pages:
            page_num = page_data["page"]
            text = page_data["text"]

            if not text:
                continue

            # Split into paragraphs or sentences
            start = 0
            text_len = len(text)

            while start < text_len:
                end = min(start + chunk_size, text_len)
                
                # If we're not at the end of the text, try to find a natural break point
                if end < text_len:
                    break_point = max(
                        text.rfind("\n\n", start, end),
                        text.rfind(". ", start, end),
                        text.rfind("! ", start, end),
                        text.rfind("? ", start, end)
                    )
                    if break_point > start + (chunk_size // 2):
                        end = break_point + 1

                chunk_content = text[start:end].strip()
                if chunk_content:
                    chunks.append({
                        "chunk_index": global_index,
                        "text": chunk_content,
                        "page_number": page_num,
                        "metadata": {
                            "chunk_index": global_index,
                            "page_number": page_num,
                            "char_count": len(chunk_content)
                        }
                    })
                    global_index += 1

                # Advance with overlap
                if end >= text_len:
                    break
                start = max(start + 1, end - chunk_overlap)

        return chunks

    @classmethod
    def process_file(
        cls,
        file_path: str,
        chunk_size: int = settings.CHUNK_SIZE,
        chunk_overlap: int = settings.CHUNK_OVERLAP
    ) -> List[Dict[str, Any]]:
        """
        Pipeline: Extract -> Clean -> Chunk
        """
        _, ext = os.path.splitext(file_path.lower())
        if ext == ".pdf":
            pages = cls.extract_text_from_pdf(file_path)
        elif ext == ".docx":
            pages = cls.extract_text_from_docx(file_path)
        elif ext == ".txt":
            pages = cls.extract_text_from_txt(file_path)
        else:
            raise DocumentProcessingError(f"Unsupported extension: {ext}")

        if not pages:
            raise DocumentProcessingError("File contains no extractable text.")

        chunks = cls.chunk_document(pages, chunk_size, chunk_overlap)
        return chunks

document_processor = DocumentProcessor()
