from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.auth import UserRegisterRequest
from app.utils.security import get_password_hash, verify_password, create_access_token
from app.core.exceptions import AuthenticationError, ValidationError
from app.utils.logger import logger

class AuthService:
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email.lower().strip()).first()

    @staticmethod
    def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def register_user(db: Session, req: UserRegisterRequest) -> User:
        existing = AuthService.get_user_by_email(db, req.email)
        if existing:
            raise ValidationError("Email is already registered")

        hashed_password = get_password_hash(req.password)
        new_user = User(
            name=req.name.strip(),
            email=req.email.lower().strip(),
            password=hashed_password,
            role="user",
            is_active=True
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        logger.info(f"User registered successfully: {new_user.email}")
        return new_user

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> User:
        user = AuthService.get_user_by_email(db, email)
        if not user:
            raise AuthenticationError("Invalid email or password")
        if not verify_password(password, user.password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("User account is inactive")
        return user

    @staticmethod
    def create_token_for_user(user: User) -> str:
        token_data = {
            "sub": user.id,
            "email": user.email,
            "role": user.role
        }
        return create_access_token(data=token_data)
