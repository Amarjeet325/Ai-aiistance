from typing import Dict, Any, Optional
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    vector_db: str
    ai_engine: str
    fast_path_cache: str
    details: Optional[Dict[str, Any]] = None
