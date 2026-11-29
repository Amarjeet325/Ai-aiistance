import uuid
from typing import List
from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.models.document import Document
from app.schemas.document import (
    DocumentResponse,
    DocumentUploadResponse,
    DocumentStatusResponse
)
from app.core.dependencies import get_current_user
from app.core.exceptions import ValidationError, NotFoundError
from app.utils.hasher import compute_file_sha256
from app.utils.sanitizer import validate_file_security
from app.services.fast_path_service import FastPathService
from app.services.storage_service import storage_service
from app.services.pinecone_service import pinecone_service
from app.services.rag_service import RAGService
from app.utils.logger import logger

router = APIRouter(prefix="/documents", tags=["Documents"])

@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Enterprise Document Ingestion Pipeline with Fast Path Optimization:
    1. Validate file extension, size (max 50MB), and magic bytes.
    2. Compute SHA256 Hash of stream.
    3. Check PostgreSQL for (file_hash, filename, file_size).
    4. If file exists: FAST PATH -> Skip extraction, embeddings & Pinecone -> Return cached.
    5. If not: Save file, create record, and trigger background chunking & vector indexing.
    """
    content = await file.read()
    file_size = len(content)

    # 1. Security Validation
    is_valid, reason = validate_file_security(file.filename, content, max_size_mb=50)
    if not is_valid:
        raise ValidationError(reason)

    # 2. Generate SHA256 Hash
    import io
    file_stream = io.BytesIO(content)
    file_hash = compute_file_sha256(file_stream)

    # 3. Check FAST PATH LAYER
    is_cached, cached_doc = FastPathService.check_cache(
        db=db,
        user_id=current_user.id,
        file_hash=file_hash,
        filename=file.filename,
        file_size=file_size
    )

    if is_cached and cached_doc:
        doc_resp = DocumentResponse.model_validate(cached_doc)
        doc_resp.fast_path_used = True
        return DocumentUploadResponse(
            message="Document already processed. Using cached embeddings.",
            fast_path=True,
            document=doc_resp
        )

    # 4. Save file to storage
    file_path = storage_service.save_file_sync(file.filename, content)

    # 5. Create new Document entry in PostgreSQL
    new_doc_id = str(uuid.uuid4())
    pinecone_namespace = pinecone_service.format_namespace(current_user.id, new_doc_id)

    document = Document(
        id=new_doc_id,
        user_id=current_user.id,
        filename=file.filename,
        file_hash=file_hash,
        file_size=file_size,
        pinecone_namespace=pinecone_namespace,
        total_chunks=0,
        status="processing"
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # 6. Run chunking, Gemini embeddings, and Pinecone upsert in background
    background_tasks.add_task(
        RAGService.process_and_index_document,
        db=db,
        document_id=document.id,
        file_path=file_path
    )

    doc_resp = DocumentResponse.model_validate(document)
    doc_resp.fast_path_used = False

    return DocumentUploadResponse(
        message="Document uploaded successfully. Processing in background.",
        fast_path=False,
        document=doc_resp
    )

@router.get("", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lists all uploaded documents for current user."""
    docs = db.query(Document).filter(Document.user_id == current_user.id).order_by(Document.created_at.desc()).all()
    return [DocumentResponse.model_validate(d) for d in docs]

@router.get("/status/{document_id}", response_model=DocumentStatusResponse)
def get_document_status(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves document processing status and chunk progress."""
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()
    if not doc:
        raise NotFoundError("Document not found")

    progress = 100 if doc.status in ["completed", "fast_path"] else (50 if doc.status == "processing" else 0)
    msg = "Ready for querying" if doc.status in ["completed", "fast_path"] else "Processing chunks & vectors..."

    return DocumentStatusResponse(
        id=doc.id,
        filename=doc.filename,
        status=doc.status,
        total_chunks=doc.total_chunks,
        progress_percentage=progress,
        message=msg
    )

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deletes document, metadata, chunks, and Pinecone vector namespace."""
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()
    if not doc:
        raise NotFoundError("Document not found")

    # Delete Pinecone namespace vectors
    pinecone_service.delete_namespace(doc.pinecone_namespace)

    # Delete from PostgreSQL (chunks cascade deleted)
    db.delete(doc)
    db.commit()
    logger.info(f"Document {document_id} and Pinecone vectors deleted.")
    return {"message": "Document deleted successfully", "id": document_id}
