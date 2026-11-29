from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel

class DocumentChunkResponse(BaseModel):
    id: str
    chunk_index: int
    page_number: int
    chunk_metadata: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class DocumentResponse(BaseModel):
    id: str
    user_id: str
    filename: str
    file_hash: str
    file_size: int
    pinecone_namespace: str
    total_chunks: int
    status: str
    created_at: datetime
    fast_path_used: Optional[bool] = False

    class Config:
        from_attributes = True

class DocumentUploadResponse(BaseModel):
    message: str
    fast_path: bool
    document: DocumentResponse

class DocumentStatusResponse(BaseModel):
    id: str
    filename: str
    status: str
    total_chunks: int
    progress_percentage: int
    message: str
