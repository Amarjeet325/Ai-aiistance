from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[str] = None
    stream: bool = True
    quick_intent: Optional[Literal["book_meeting", "our_services", "career_opportunities", "talk_to_human"]] = None

class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    feedback: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ConversationResponse(BaseModel):
    id: str
    user_id: str
    title: str
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0
    messages: Optional[List[MessageResponse]] = []

    class Config:
        from_attributes = True

class ConversationUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    is_pinned: Optional[bool] = None

class FeedbackRequest(BaseModel):
    feedback: Literal["like", "dislike"]
