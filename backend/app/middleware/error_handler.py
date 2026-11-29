from fastapi import Request
from starlette.responses import JSONResponse
from app.core.exceptions import EnterpriseChatbotException
from app.utils.logger import logger

async def enterprise_exception_handler(request: Request, exc: EnterpriseChatbotException):
    logger.warning(f"Business Exception on {request.method} {request.url.path}: {exc.message} ({exc.status_code})")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.message,
            "details": exc.details,
            "status_code": exc.status_code
        }
    )

async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Exception on {request.method} {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "An internal server error occurred. Please contact system support.",
            "status_code": 500
        }
    )
