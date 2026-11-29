from fastapi import HTTPException, status
from typing import Any, Optional, Dict

class EnterpriseChatbotException(Exception):
    """Base exception for the application."""
    def __init__(self, message: str, status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}

class AuthenticationError(EnterpriseChatbotException):
    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(message, status_code=status.HTTP_401_UNAUTHORIZED)

class AuthorizationError(EnterpriseChatbotException):
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message, status_code=status.HTTP_403_FORBIDDEN)

class NotFoundError(EnterpriseChatbotException):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=status.HTTP_404_NOT_FOUND)

class ValidationError(EnterpriseChatbotException):
    def __init__(self, message: str = "Validation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, details=details)

class DocumentProcessingError(EnterpriseChatbotException):
    def __init__(self, message: str = "Failed to process document", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=status.HTTP_400_BAD_REQUEST, details=details)

class RateLimitError(EnterpriseChatbotException):
    def __init__(self, message: str = "Rate limit exceeded. Please wait a moment."):
        super().__init__(message, status_code=status.HTTP_429_TOO_MANY_REQUESTS)

class SecurityViolationError(EnterpriseChatbotException):
    def __init__(self, message: str = "Security policy violation detected"):
        super().__init__(message, status_code=status.HTTP_400_BAD_REQUEST)
