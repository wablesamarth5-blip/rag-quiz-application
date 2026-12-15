from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Literal, Optional

from app.config import get_settings
from app.models.schemas import ProcessingStatus


STATUS_PROGRESS_MAP: dict[ProcessingStatus, int] = {
    ProcessingStatus.WAITING: 0,
    ProcessingStatus.UPLOADING: 15,
    ProcessingStatus.EXTRACTING: 30,
    ProcessingStatus.CHUNKING: 50,
    ProcessingStatus.EMBEDDING: 70,
    ProcessingStatus.STORING: 88,
    ProcessingStatus.COMPLETED: 100,
    ProcessingStatus.ERROR: 0,
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class DocumentRecord:
    document_id: str
    filename: str
    file_path: str
    file_size: int
    status: ProcessingStatus
    progress: int = 0
    page_count: Optional[int] = None
    chunk_count: Optional[int] = None
    word_count: Optional[int] = None
    error: Optional[str] = None
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)


@dataclass
class StoredQuestion:
    question_id: str
    question_number: int
    question: str
    options: dict[Literal["A", "B", "C", "D"], str]
    correct_answer: Literal["A", "B", "C", "D"]
    explanation: str
    reference: str


@dataclass
class QuizRecord:
    quiz_id: str
    document_id: str
    filename: str
    questions: list[StoredQuestion]
    created_at: str = field(default_factory=utc_now_iso)
    submitted: bool = False
    submitted_at: Optional[str] = None


class StateStore:
    """Thread-safe persistent store for document statuses and quiz answer keys."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        settings = get_settings()
        self._data_dir = data_dir or settings.resolved_data_dir
        self._docs_file = self._data_dir / "documents.json"
        self._quizzes_file = self._data_dir / "quizzes.json"
        self._lock = threading.Lock()
        self._documents: dict[str, DocumentRecord] = {}
        self._quizzes: dict[str, QuizRecord] = {}
        self._load()

    def _load(self) -> None:
        if self._docs_file.exists():
            try:
                raw_docs = json.loads(self._docs_file.read_text(encoding="utf-8"))
                for doc_id, item in raw_docs.items():
                    item["status"] = ProcessingStatus(item["status"])
                    self._documents[doc_id] = DocumentRecord(**item)
            except Exception:
                self._documents = {}

        if self._quizzes_file.exists():
            try:
                raw_quizzes = json.loads(self._quizzes_file.read_text(encoding="utf-8"))
                for quiz_id, item in raw_quizzes.items():
                    questions = [StoredQuestion(**q) for q in item["questions"]]
                    item["questions"] = questions
                    self._quizzes[quiz_id] = QuizRecord(**item)
            except Exception:
                self._quizzes = {}

    def _save_documents(self) -> None:
        payload = {}
        for doc_id, rec in self._documents.items():
            data = asdict(rec)
            data["status"] = rec.status.value
            payload[doc_id] = data
        self._docs_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _save_quizzes(self) -> None:
        payload = {quiz_id: asdict(rec) for quiz_id, rec in self._quizzes.items()}
        self._quizzes_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def create_document(
        self,
        document_id: str,
        filename: str,
        file_path: str,
        file_size: int,
        status: ProcessingStatus = ProcessingStatus.EXTRACTING,
    ) -> DocumentRecord:
        with self._lock:
            now = utc_now_iso()
            record = DocumentRecord(
                document_id=document_id,
                filename=filename,
                file_path=file_path,
                file_size=file_size,
                status=status,
                progress=STATUS_PROGRESS_MAP[status],
                created_at=now,
                updated_at=now,
            )
            self._documents[document_id] = record
            self._save_documents()
            return record

    def update_document(
        self,
        document_id: str,
        status: ProcessingStatus,
        page_count: Optional[int] = None,
        chunk_count: Optional[int] = None,
        word_count: Optional[int] = None,
        error: Optional[str] = None,
    ) -> Optional[DocumentRecord]:
        with self._lock:
            record = self._documents.get(document_id)
            if not record:
                return None
            record.status = status
            record.progress = STATUS_PROGRESS_MAP[status]
            if page_count is not None:
                record.page_count = page_count
            if chunk_count is not None:
                record.chunk_count = chunk_count
            if word_count is not None:
                record.word_count = word_count
            if error is not None:
                record.error = error
            record.updated_at = utc_now_iso()
            self._save_documents()
            return record

    def get_document(self, document_id: str) -> Optional[DocumentRecord]:
        with self._lock:
            return self._documents.get(document_id)

    def save_quiz(self, quiz: QuizRecord) -> QuizRecord:
        with self._lock:
            self._quizzes[quiz.quiz_id] = quiz
            self._save_quizzes()
            return quiz

    def get_quiz(self, quiz_id: str) -> Optional[QuizRecord]:
        with self._lock:
            return self._quizzes.get(quiz_id)

    def mark_quiz_submitted(self, quiz_id: str) -> Optional[QuizRecord]:
        with self._lock:
            quiz = self._quizzes.get(quiz_id)
            if not quiz:
                return None
            quiz.submitted = True
            quiz.submitted_at = utc_now_iso()
            self._save_quizzes()
            return quiz


_state_store: Optional[StateStore] = None
_state_lock = threading.Lock()


def get_state_store() -> StateStore:
    global _state_store
    if _state_store is None:
        with _state_lock:
            if _state_store is None:
                _state_store = StateStore()
    return _state_store
