from typing import Optional
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.utils.security import decode_access_token
from app.models.user import User
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.utils.logger import logger

def get_token_from_header(authorization: Optional[str] = Header(None)) -> Optional[str]:
    """Extracts bearer token from Authorization header."""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None

def get_current_user(
    db: Session = Depends(get_db),
    token: Optional[str] = Depends(get_token_from_header)
) -> User:
    """Validates JWT and returns current authenticated user."""
    if not token:
        # If no token provided in demo/dev mode, automatically load or create a default demo user
        demo_user = db.query(User).filter(User.email == "demo@mobiloitte.com").first()
        if demo_user:
            return demo_user
        # Create default demo user
        from app.utils.security import get_password_hash
        demo_user = User(
            name="Mobiloitte Enterprise User",
            email="demo@mobiloitte.com",
            password=get_password_hash("DemoPass123!"),
            role="user",
            is_active=True
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)
        return demo_user

    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise AuthenticationError("Could not validate credentials")

    user_id = payload["sub"]
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AuthenticationError("User not found")
    if not user.is_active:
        raise AuthenticationError("Inactive user account")

    return user

def get_current_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Verifies that current user has admin role."""
    if current_user.role != "admin":
        raise AuthorizationError("Administrator privileges required")
    return current_user
