from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=20)
    document_id: Optional[str] = None

class SearchResultItem(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    score: float
    page_number: int
    content: str
    metadata: Optional[Dict[str, Any]] = None

class SearchResponse(BaseModel):
    query: str
    total_found: int
    results: List[SearchResultItem]
