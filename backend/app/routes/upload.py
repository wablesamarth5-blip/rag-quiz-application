from pathlib import Path
import re
import uuid
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.models.schemas import DocumentStatusResponse, ProcessingStatus, UploadResponse
from app.services.document_store import get_state_store
from app.services.rag_pipeline import process_document_pipeline


router = APIRouter(prefix="/api", tags=["Documents"])


def _sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "document.pdf"


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_200_OK)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> UploadResponse:
    """Validate and store an uploaded PDF, then start background RAG indexing."""
    settings = get_settings()
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file provided.",
        )

    safe_name = _sanitize_filename(file.filename)
    if not safe_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only PDF (.pdf) files are allowed.",
        )

    content_type = (file.content_type or "").lower()
    if content_type and content_type not in (
        "application/pdf",
        "application/x-pdf",
        "application/octet-stream",
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MIME type. Please upload a valid PDF document.",
        )

    chunks: list[bytes] = []
    file_size = 0
    max_bytes = settings.max_file_size_bytes
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        file_size += len(chunk)
        if file_size > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds the maximum allowed size of {settings.max_file_size_mb} MB.",
            )
        chunks.append(chunk)

    content = b"".join(chunks)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded PDF file is empty.",
        )

    if b"%PDF-" not in content[:1024]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file signature. Please upload an authentic PDF document.",
        )

    document_id = f"doc_{uuid.uuid4().hex[:12]}"
    saved_path = settings.resolved_upload_dir / f"{document_id}_{safe_name}"
    saved_path.write_bytes(content)

    state_store = get_state_store()
    state_store.create_document(
        document_id=document_id,
        filename=safe_name,
        file_path=str(saved_path),
        file_size=file_size,
        status=ProcessingStatus.EXTRACTING,
    )

    background_tasks.add_task(
        process_document_pipeline,
        document_id=document_id,
        file_path_str=str(saved_path),
        filename=safe_name,
    )

    return UploadResponse(
        document_id=document_id,
        filename=safe_name,
        file_size=file_size,
        status=ProcessingStatus.EXTRACTING,
        message="PDF uploaded successfully. Document processing started.",
    )


@router.get("/status/{document_id}", response_model=DocumentStatusResponse)
def get_document_status(document_id: str) -> DocumentStatusResponse:
    """Return real-time processing status and metadata for an uploaded PDF."""
    record = get_state_store().get_document(document_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' was not found.",
        )

    return DocumentStatusResponse(
        document_id=record.document_id,
        filename=record.filename,
        file_size=record.file_size,
        status=record.status,
        progress=record.progress,
        page_count=record.page_count,
        chunk_count=record.chunk_count,
        word_count=record.word_count,
        error=record.error,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )
