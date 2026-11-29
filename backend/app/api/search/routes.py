from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.rag import SearchRequest, SearchResponse, SearchResultItem
from app.core.dependencies import get_current_user
from app.services.rag_service import rag_service

router = APIRouter(prefix="/search", tags=["Search"])

@router.post("", response_model=SearchResponse)
def semantic_search(
    req: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Executes semantic vector search across user's Pinecone namespaces.
    Returns matched chunks with cosine similarity score and document context.
    """
    matches = rag_service.retrieve_context(
        user_id=current_user.id,
        query=req.query,
        top_k=req.top_k,
        document_id=req.document_id
    )

    items = []
    for m in matches:
        meta = m.get("metadata", {})
        items.append(SearchResultItem(
            chunk_id=m.get("id", ""),
            document_id=meta.get("document_id", ""),
            filename=meta.get("filename", "Unknown"),
            score=round(float(m.get("score", 0.0)), 4),
            page_number=int(meta.get("page_number", 1)),
            content=meta.get("text", ""),
            metadata=meta
        ))

    return SearchResponse(
        query=req.query,
        total_found=len(items),
        results=items
    )
