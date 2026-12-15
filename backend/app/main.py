from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.models.schemas import HealthResponse
from app.routes import evaluation, quiz, upload
from app.services.embedding_service import get_embedding_service
from app.services.vector_store import get_vector_store


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.resolved_upload_dir
    settings.resolved_chroma_path
    settings.resolved_data_dir
    get_vector_store()
    logger.info("RAG Quiz Generator backend initialized.")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RAG Quiz Generator API",
        description="Retrieval-Augmented Generation Quiz API using PyMuPDF, Sentence Transformers, ChromaDB, and Google Gemini.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(upload.router)
    app.include_router(quiz.router)
    app.include_router(evaluation.router)

    @app.get("/api/health", response_model=HealthResponse, tags=["Health"])
    def health_check() -> HealthResponse:
        vector_ok, chunk_count = get_vector_store().health_check()
        embedding_service = get_embedding_service()
        gemini_configured = bool(
            settings.gemini_api_key
            and settings.gemini_api_key.strip()
            and settings.gemini_api_key.strip() != "your_gemini_api_key"
        )
        return HealthResponse(
            status="healthy" if vector_ok else "degraded",
            vector_db_status="connected" if vector_ok else "unavailable",
            vector_db_chunks=chunk_count,
            embedding_model=settings.embedding_model,
            embedding_loaded=embedding_service.is_loaded,
            gemini_configured=gemini_configured,
            gemini_model=settings.gemini_model,
        )

    return app


app = create_app()
