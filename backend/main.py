"""
VORA – FastAPI main entrypoint
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from database.mongodb_client import connect_db, close_db
from api.auth import router as auth_router
from api.validation import router as validation_router
from api.share import router as share_router
from api.websocket import router as ws_router
from api.pdf import router as pdf_router
from api.versioning import router as versioning_router
from api.analytics import router as analytics_router
from api.comments import router as comments_router
from api.chat import router as chat_router

import services.doc_theme  # Triggers verify_theme_invariants on startup

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """App startup/shutdown lifecycle."""
    logger.info("🚀 VORA backend starting...")

    # Connect to MongoDB Atlas
    await connect_db()

    # Seed knowledge base on first startup (no-op if already seeded)
    try:
        from rag.ingestion import seed_knowledge_base
        seed_knowledge_base()
        logger.info("✅ RAG knowledge base ready")
    except Exception as e:
        logger.warning(f"RAG seed skipped: {e}")

    yield

    await close_db()
    logger.info("👋 VORA backend shutting down")


app = FastAPI(
    title="VORA API",
    description="AI Powered Multi-Agent Startup Validation Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from api.geo import router as geo_router
from api.admin import router as admin_router

# Routers
app.include_router(auth_router)
app.include_router(validation_router)
app.include_router(share_router)
app.include_router(ws_router)
app.include_router(pdf_router)
app.include_router(versioning_router)
app.include_router(analytics_router)
app.include_router(comments_router)
app.include_router(chat_router)
app.include_router(geo_router)
app.include_router(admin_router)

@app.get("/")
async def root():
    return {"message": "VORA API is running", "docs": "/docs", "version": "1.0.0"}


@app.get("/health")
async def health():
    from config import _ENV_FILE, Settings
    import os
    return {
        "status": "healthy",
        "env_file_path": str(_ENV_FILE),
        "env_file_exists": _ENV_FILE.exists(),
        "env_file_text": _ENV_FILE.read_text() if _ENV_FILE.exists() else "",
        "settings_uri": Settings().mongodb_uri
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
