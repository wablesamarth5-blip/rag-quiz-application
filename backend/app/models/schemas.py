from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


OptionKey = Literal["A", "B", "C", "D"]


class ProcessingStatus(str, Enum):
    WAITING = "Waiting for upload"
    UPLOADING = "Uploading"
    EXTRACTING = "Extracting text"
    CHUNKING = "Creating chunks"
    EMBEDDING = "Generating embeddings"
    STORING = "Storing in vector database"
    COMPLETED = "Processing completed"
    ERROR = "Error"


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    file_size: int
    status: ProcessingStatus
    message: str


class DocumentStatusResponse(BaseModel):
    document_id: str
    filename: str
    file_size: int
    status: ProcessingStatus
    progress: int = Field(ge=0, le=100)
    page_count: Optional[int] = None
    chunk_count: Optional[int] = None
    word_count: Optional[int] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str


class GenerateQuizRequest(BaseModel):
    document_id: str = Field(..., min_length=1)


class QuizQuestionPublic(BaseModel):
    question_id: str
    question_number: int = Field(..., ge=1, le=5)
    question: str
    options: dict[OptionKey, str]


class GenerateQuizResponse(BaseModel):
    quiz_id: str
    document_id: str
    filename: str
    total_questions: int = 5
    questions: list[QuizQuestionPublic]
    created_at: str


class GeneratedMCQ(BaseModel):
    """Structured MCQ schema returned by Gemini."""

    question: str = Field(..., min_length=10)
    option_a: str = Field(..., min_length=1)
    option_b: str = Field(..., min_length=1)
    option_c: str = Field(..., min_length=1)
    option_d: str = Field(..., min_length=1)
    correct_answer: OptionKey
    explanation: str = Field(..., min_length=10)
    reference: str = Field(..., min_length=1)

    @field_validator("question", "option_a", "option_b", "option_c", "option_d", "explanation", "reference")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned


class GeneratedQuizSchema(BaseModel):
    """Structured quiz container for Gemini JSON output."""

    questions: list[GeneratedMCQ] = Field(..., min_length=5, max_length=5)


class SubmitQuizRequest(BaseModel):
    quiz_id: str = Field(..., min_length=1)
    answers: dict[str, OptionKey]


class QuestionEvaluation(BaseModel):
    question_id: str
    question_number: int
    question: str
    options: dict[OptionKey, str]
    selected_answer: OptionKey
    correct_answer: OptionKey
    is_correct: bool
    explanation: str
    reference: str


class SubmitQuizResponse(BaseModel):
    quiz_id: str
    document_id: str
    filename: str
    total_questions: int
    correct_answers: int
    incorrect_answers: int
    score_percentage: float
    score_display: str
    evaluations: list[QuestionEvaluation]
    submitted_at: str


class HealthResponse(BaseModel):
    status: str
    vector_db_status: str
    vector_db_chunks: int
    embedding_model: str
    embedding_loaded: bool
    gemini_configured: bool
    gemini_model: str
