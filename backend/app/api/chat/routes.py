import json
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse, PlainTextResponse
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.chat import (
    ChatRequest,
    ConversationResponse,
    MessageResponse,
    ConversationUpdateRequest,
    FeedbackRequest
)
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError, SecurityViolationError
from app.services.rag_service import rag_service
from app.utils.sanitizer import sanitize_text, check_prompt_injection
from app.utils.logger import logger

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("")
async def create_chat_message(
    req: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Creates a new message and streams AI response via Server-Sent Events (SSE).
    Implements conversation memory, RAG context retrieval, and auto title generation.
    """
    clean_message = sanitize_text(req.message)
    is_safe, reason = check_prompt_injection(clean_message)
    if not is_safe:
        logger.warning(f"Prompt injection attempt blocked from user {current_user.id}: {reason}")
        raise SecurityViolationError("Your message could not be processed due to a security policy violation.")

    # 1. Resolve or create conversation
    conversation = None
    if req.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == req.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        if not conversation:
            raise NotFoundError("Conversation not found")
    else:
        # Auto generate title from first 5-7 words
        title_words = clean_message.split()[:6]
        auto_title = " ".join(title_words) if title_words else "New Conversation"
        if len(auto_title) > 50:
            auto_title = auto_title[:47] + "..."

        conversation = Conversation(
            user_id=current_user.id,
            title=auto_title.capitalize()
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # 2. Save User Message
    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=clean_message
    )
    db.add(user_msg)
    db.commit()

    # 3. Stream generator wrapper that accumulates response and saves to DB
    async def sse_event_generator():
        # First send conversation_id metadata event
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conversation.id, 'title': conversation.title})}\n\n"

        accumulated_text = []

        async for chunk_json_str in rag_service.execute_rag_pipeline(
            db=db,
            user_id=current_user.id,
            question=clean_message,
            conversation_id=conversation.id,
            quick_intent=req.quick_intent
        ):
            chunk_data = json.loads(chunk_json_str)
            token = chunk_data.get("token", "")
            accumulated_text.append(token)
            yield f"data: {chunk_json_str}\n\n"

        # Save Assistant Message upon completion
        full_content = "".join(accumulated_text).strip()
        if full_content:
            assistant_msg = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=full_content
            )
            db.add(assistant_msg)
            # Update conversation timestamp
            conversation.updated_at = datetime.now(timezone.utc)
            db.commit()
            yield f"data: {json.dumps({'type': 'saved', 'message_id': assistant_msg.id})}\n\n"

    return StreamingResponse(
        sse_event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@router.get("/history", response_model=List[ConversationResponse])
def get_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    search: Optional[str] = Query(None)
):
    """Returns all conversations for current user, ordered by pinned first then recent."""
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if search:
        query = query.filter(Conversation.title.ilike(f"%{search.strip()}%"))

    conversations = query.order_by(Conversation.is_pinned.desc(), Conversation.updated_at.desc()).all()

    result = []
    for c in conversations:
        count = db.query(Message).filter(Message.conversation_id == c.id).count()
        resp = ConversationResponse.model_validate(c)
        resp.message_count = count
        result.append(resp)
    return result

@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation_details(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns conversation thread and all messages."""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conversation:
        raise NotFoundError("Conversation not found")

    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at.asc()).all()

    resp = ConversationResponse.model_validate(conversation)
    resp.messages = [MessageResponse.model_validate(m) for m in messages]
    resp.message_count = len(messages)
    return resp

@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation(
    conversation_id: str,
    req: ConversationUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Renames or pins/unpins a conversation."""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conversation:
        raise NotFoundError("Conversation not found")

    if req.title is not None:
        conversation.title = req.title.strip()
    if req.is_pinned is not None:
        conversation.is_pinned = req.is_pinned

    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(conversation)
    return ConversationResponse.model_validate(conversation)

@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deletes conversation and associated messages."""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conversation:
        raise NotFoundError("Conversation not found")

    db.delete(conversation)
    db.commit()
    return {"message": "Conversation deleted successfully", "id": conversation_id}

@router.post("/messages/{message_id}/feedback")
def submit_message_feedback(
    message_id: str,
    req: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Submits like or dislike rating on an AI response."""
    msg = db.query(Message).filter(Message.id == message_id).first()
    if not msg:
        raise NotFoundError("Message not found")

    msg.feedback = req.feedback
    db.commit()
    return {"message": "Feedback recorded", "message_id": message_id, "feedback": req.feedback}

@router.get("/{conversation_id}/export")
def export_conversation(
    conversation_id: str,
    export_format: str = Query("markdown", regex="^(markdown|json|txt)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Exports conversation in Markdown, JSON, or TXT format."""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    if not conversation:
        raise NotFoundError("Conversation not found")

    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at.asc()).all()

    if export_format == "json":
        export_data = {
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat(),
            "messages": [{"role": m.role, "content": m.content, "timestamp": m.created_at.isoformat()} for m in messages]
        }
        return export_data
    elif export_format == "markdown":
        md_lines = [f"# {conversation.title}\n", f"*Exported on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}*\n\n---\n"]
        for m in messages:
            speaker = "🧑 **User**" if m.role == "user" else "🤖 **Mobiloitte AI**"
            md_lines.append(f"{speaker} *({m.created_at.strftime('%H:%M:%S')}):*\n\n{m.content}\n\n---\n")
        return PlainTextResponse("".join(md_lines), media_type="text/markdown")
    else:
        txt_lines = [f"Title: {conversation.title}\nExported: {datetime.now(timezone.utc).isoformat()}\n\n"]
        for m in messages:
            txt_lines.append(f"[{m.role.upper()}]: {m.content}\n\n")
        return PlainTextResponse("".join(txt_lines), media_type="text/plain")
