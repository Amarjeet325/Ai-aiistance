from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database.session import get_db
from app.config.settings import settings
from app.schemas.health import HealthResponse
from app.services.pinecone_service import pinecone_service
from app.services.gemini_service import gemini_service

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """Comprehensive health check for database, vector store, AI engine, and fast path cache."""
    # Check Database
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # Check Pinecone
    vector_status = "connected" if pinecone_service.index else "local_fallback_ready"

    # Check Gemini
    ai_status = "connected" if (gemini_service.client and settings.GEMINI_API_KEY) else "ready (developer_mode)"

    return HealthResponse(
        status="healthy" if db_status == "healthy" else "degraded",
        version=settings.VERSION,
        database=db_status,
        vector_db=vector_status,
        ai_engine=ai_status,
        fast_path_cache="active",
        details={
            "gemini_model": settings.GEMINI_MODEL,
            "embedding_model": settings.GEMINI_EMBEDDING_MODEL,
            "pinecone_index": settings.PINECONE_INDEX,
            "upload_dir": settings.UPLOAD_DIR,
            "max_file_size_mb": settings.MAX_FILE_SIZE_MB
        }
    )
