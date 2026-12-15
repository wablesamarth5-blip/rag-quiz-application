from fastapi import APIRouter, HTTPException, status

from app.models.schemas import (
    GenerateQuizRequest,
    GenerateQuizResponse,
    ProcessingStatus,
    QuizQuestionPublic,
)
from app.services.document_store import get_state_store
from app.services.quiz_generator import QuizGenerationError, generate_quiz_for_document


router = APIRouter(prefix="/api", tags=["Quiz"])


@router.post("/generate-quiz", response_model=GenerateQuizResponse)
def generate_quiz(payload: GenerateQuizRequest) -> GenerateQuizResponse:
    """Retrieve relevant chunks from ChromaDB and generate 5 MCQs via Gemini."""
    state_store = get_state_store()
    doc = state_store.get_document(payload.document_id)

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{payload.document_id}' was not found.",
        )

    if doc.status == ProcessingStatus.ERROR:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=doc.error or "Document processing failed. Please upload a valid PDF.",
        )

    if doc.status != ProcessingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Document is not ready for quiz generation (current status: {doc.status.value}).",
        )

    try:
        quiz_record = generate_quiz_for_document(
            document_id=doc.document_id,
            filename=doc.filename,
        )
    except QuizGenerationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    public_questions = [
        QuizQuestionPublic(
            question_id=q.question_id,
            question_number=q.question_number,
            question=q.question,
            options=q.options,
        )
        for q in quiz_record.questions
    ]

    return GenerateQuizResponse(
        quiz_id=quiz_record.quiz_id,
        document_id=quiz_record.document_id,
        filename=quiz_record.filename,
        total_questions=len(public_questions),
        questions=public_questions,
        created_at=quiz_record.created_at,
    )
