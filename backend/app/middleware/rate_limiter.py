import time
from typing import Dict, List
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from app.config.settings import settings
from app.utils.logger import logger

class RateLimiterMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_minute: int = settings.RATE_LIMIT_PER_MINUTE):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        # client_ip -> list of request timestamps
        self.clients: Dict[str, List[float]] = {}

    async def dispatch(self, request: Request, call_next):
        # Bypass health endpoint and docs from rate limit
        path = request.url.path
        if path.startswith("/docs") or path.startswith("/openapi") or path == "/health" or path == "/api/v1/health":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = 60.0  # 1 minute

        if client_ip not in self.clients:
            self.clients[client_ip] = []

        # Remove timestamps older than 60 seconds
        self.clients[client_ip] = [ts for ts in self.clients[client_ip] if now - ts < window]

        if len(self.clients[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for client: {client_ip}")
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Too many requests. Please wait a moment.",
                    "status_code": 429
                }
            )

        self.clients[client_ip].append(now)
        response = await call_next(request)
        return response
