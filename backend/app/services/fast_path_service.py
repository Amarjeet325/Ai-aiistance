from typing import Optional, Tuple
from sqlalchemy.orm import Session
from app.models.document import Document
from app.utils.logger import logger

class FastPathService:
    @staticmethod
    def check_cache(
        db: Session,
        user_id: str,
        file_hash: str,
        filename: str,
        file_size: int
    ) -> Tuple[bool, Optional[Document]]:
        """
        FAST PATH LAYER:
        Searches PostgreSQL using:
        - SHA256 Hash
        - File Name
        - File Size

        If matching completed document exists for this user (or globally in enterprise):
        Returns (True, cached_document).
        Embeddings generation and document parsing are skipped completely.
        """
        # First check if this user already uploaded this exact file
        existing_doc = db.query(Document).filter(
            Document.user_id == user_id,
            Document.file_hash == file_hash,
            Document.filename == filename,
            Document.file_size == file_size,
            Document.status.in_(["completed", "fast_path"])
        ).first()

        if existing_doc:
            logger.info(
                f"⚡ FAST PATH HIT (User Cache): {filename} (Hash: {file_hash[:8]}...) "
                f"using existing Pinecone namespace: {existing_doc.pinecone_namespace}"
            )
            return True, existing_doc

        # Second check: cross-user dedup / enterprise cache:
        # If another user or system already processed this identical file hash & size,
        # we can clone the metadata and reuse the pinecone namespace directly!
        global_existing = db.query(Document).filter(
            Document.file_hash == file_hash,
            Document.file_size == file_size,
            Document.status.in_(["completed", "fast_path"])
        ).first()

        if global_existing:
            logger.info(
                f"⚡ FAST PATH HIT (Enterprise Deduplication): {filename} (Hash: {file_hash[:8]}...) "
                f"Reusing existing Pinecone namespace: {global_existing.pinecone_namespace}"
            )
            # Create a user reference pointing to the existing Pinecone namespace
            new_ref_doc = Document(
                user_id=user_id,
                filename=filename,
                file_hash=file_hash,
                file_size=file_size,
                pinecone_namespace=global_existing.pinecone_namespace,
                total_chunks=global_existing.total_chunks,
                status="fast_path"
            )
            db.add(new_ref_doc)
            db.commit()
            db.refresh(new_ref_doc)
            return True, new_ref_doc

        return False, None
