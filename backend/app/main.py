from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.database.session import init_db, SessionLocal
from app.models.user import User
from app.utils.security import get_password_hash
from app.utils.logger import logger
from app.core.exceptions import EnterpriseChatbotException
from app.middleware.error_handler import enterprise_exception_handler, global_exception_handler
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.middleware.rate_limiter import RateLimiterMiddleware

# Import Routers
from app.api.auth.routes import router as auth_router
from app.api.chat.routes import router as chat_router
from app.api.documents.routes import router as documents_router
from app.api.search.routes import router as search_router
from app.api.health.routes import router as health_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize DB and ensure demo admin/user exists
    logger.info("Initializing Enterprise AI Chatbot Backend...")
    init_db()

    # Seed initial demo user if needed
    db = SessionLocal()
    try:
        demo_user = db.query(User).filter(User.email == "demo@mobiloitte.com").first()
        if not demo_user:
            demo_user = User(
                name="Mobiloitte Enterprise User",
                email="demo@mobiloitte.com",
                password=get_password_hash("DemoPass123!"),
                role="admin",
                is_active=True
            )
            db.add(demo_user)
            db.commit()
            logger.info("Created default demo user: demo@mobiloitte.com / DemoPass123!")
    except Exception as e:
        logger.warning(f"Error seeding demo user: {e}")
    finally:
        db.close()

    yield
    # Shutdown
    logger.info("Shutting down Enterprise AI Chatbot Backend...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Enterprise AI Chatbot API inspired by ChatGPT and Mobiloitte UI with Fast Path RAG, Pinecone, Neon PostgreSQL, and Gemini 2.5 Flash.",
    lifespan=lifespan
)

# Exception handlers
app.add_exception_handler(EnterpriseChatbotException, enterprise_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

# Middlewares
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimiterMiddleware, requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(health_router, prefix="")
app.include_router(auth_router, prefix="")
app.include_router(chat_router, prefix="")
app.include_router(documents_router, prefix="")
app.include_router(search_router, prefix="")

# Also mount under /api/v1 for versioned routing
app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
app.include_router(documents_router, prefix=settings.API_V1_STR)
app.include_router(search_router, prefix=settings.API_V1_STR)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
