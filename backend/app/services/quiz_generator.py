import logging
import re
import time
import uuid
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import ValidationError

from app.config import get_settings
from app.models.schemas import GeneratedMCQ, GeneratedQuizSchema
from app.services.document_store import QuizRecord, StoredQuestion, get_state_store
from app.services.rag_pipeline import (
    RAGPipelineError,
    format_context_for_prompt,
    retrieve_relevant_context,
)


logger = logging.getLogger(__name__)


class QuizGenerationError(Exception):
    """Raised when quiz generation fails due to configuration, rate limits, or validation."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.status_code = status_code


def _normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _validate_quiz_quality(quiz: GeneratedQuizSchema) -> None:
    if len(quiz.questions) != 5:
        raise ValueError(f"Expected exactly 5 questions, got {len(quiz.questions)}.")

    seen_questions: list[set[str]] = []
    seen_stems: set[str] = set()

    for idx, item in enumerate(quiz.questions, start=1):
        stem_norm = _normalize_text(item.question)
        if stem_norm in seen_stems:
            raise ValueError(f"Duplicate question detected at item {idx}.")
        seen_stems.add(stem_norm)

        tokens = set(stem_norm.split())
        for prev_tokens in seen_questions:
            if tokens and prev_tokens:
                overlap = len(tokens & prev_tokens) / max(len(tokens), len(prev_tokens))
                if overlap > 0.8:
                    raise ValueError(
                        f"Near-duplicate question detected at item {idx}."
                    )
        seen_questions.append(tokens)

        options = [item.option_a, item.option_b, item.option_c, item.option_d]
        normalized_options = [_normalize_text(opt) for opt in options]
        if len(set(normalized_options)) != 4:
            raise ValueError(f"Question {idx} contains duplicate option texts.")


def _build_quiz_prompt(context_text: str, retry_feedback: str = "") -> str:
    feedback_block = ""
    if retry_feedback:
        feedback_block = (
            f"\nPREVIOUS ATTEMPT FAILED VALIDATION: {retry_feedback}\n"
            "Fix that issue strictly in this attempt.\n"
        )

    return (
        "You are an expert educational assessment designer.\n"
        "Generate EXACTLY 5 distinct multiple-choice questions strictly and exclusively "
        "from the retrieved document context provided below.\n\n"
        "STRICT RULES:\n"
        "1. Generate exactly 5 questions.\n"
        "2. Each question must have exactly 4 distinct options: option_a, option_b, option_c, option_d.\n"
        "3. Only ONE option may be correct, indicated by correct_answer ('A', 'B', 'C', or 'D').\n"
        "4. Base every question, correct answer, and explanation ONLY on facts explicitly stated in the retrieved context. "
        "Do NOT use outside knowledge.\n"
        "5. Difficulty should be easy-to-moderate, testing clear comprehension of the document.\n"
        "6. Ensure all 5 questions cover different facts/concepts (no duplicate or repetitive questions).\n"
        "7. Distractors must be plausible yet clearly incorrect based on the document.\n"
        "8. Include a concise explanation citing why the correct answer is right.\n"
        "9. Include the supporting page/chunk reference in `reference` (e.g., 'Page 2').\n"
        f"{feedback_block}\n"
        "RETRIEVED DOCUMENT CONTEXT:\n"
        f"{context_text}\n"
    )


def _create_gemini_client() -> tuple[genai.Client, str]:
    settings = get_settings()
    api_key = (settings.gemini_api_key or "").strip()
    if not api_key or api_key == "your_gemini_api_key":
        raise QuizGenerationError(
            "Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env.",
            status_code=503,
        )
    model_name = (settings.gemini_model or "").strip()
    if not model_name:
        raise QuizGenerationError(
            "Gemini model is not configured. Set GEMINI_MODEL in backend/.env.",
            status_code=500,
        )
    client = genai.Client(api_key=api_key)
    return client, model_name


def _classify_gemini_api_error(exc: APIError, model_name: str) -> tuple[int, str, bool]:
    """Map Gemini SDK APIError to (http_status_code, user_message, should_retry)."""
    code = getattr(exc, "code", None)
    msg = str(exc)
    msg_upper = msg.upper()

    if code == 404 or "NOT_FOUND" in msg_upper or "404" in msg:
        return (
            404,
            f"Gemini model '{model_name}' was not found or is unavailable (404). "
            "Verify GEMINI_MODEL in backend/.env.",
            False,
        )
    if code in (401, 403) or "API_KEY_INVALID" in msg_upper or "PERMISSION_DENIED" in msg_upper:
        return (
            503,
            "Invalid or unauthorized Gemini API key. Please check GEMINI_API_KEY in backend/.env.",
            False,
        )
    if code == 429 or "RESOURCE_EXHAUSTED" in msg_upper or "429" in msg:
        return (
            429,
            "Gemini API rate limit or quota exceeded (429). Please wait briefly and try again.",
            True,
        )
    if code in (500, 502, 503, 504) or "INTERNAL" in msg_upper or "500" in msg:
        return (
            500,
            "Gemini API encountered an internal server error (500). Please try again shortly.",
            True,
        )
    return (
        502,
        f"Gemini API error during quiz generation: {msg}",
        True,
    )


def _to_stored_questions(items: list[GeneratedMCQ]) -> list[StoredQuestion]:
    stored: list[StoredQuestion] = []
    for idx, item in enumerate(items, start=1):
        stored.append(
            StoredQuestion(
                question_id=f"q_{idx}_{uuid.uuid4().hex[:8]}",
                question_number=idx,
                question=item.question,
                options={
                    "A": item.option_a,
                    "B": item.option_b,
                    "C": item.option_c,
                    "D": item.option_d,
                },
                correct_answer=item.correct_answer,
                explanation=item.explanation,
                reference=item.reference,
            )
        )
    return stored


def generate_quiz_for_document(document_id: str, filename: str) -> QuizRecord:
    """Run RAG retrieval and generate + validate exactly 5 MCQs via Gemini."""
    client, model_name = _create_gemini_client()

    try:
        chunks, _queries = retrieve_relevant_context(
            document_id=document_id,
            client=client,
            model_name=model_name,
            max_chunks=12,
        )
    except APIError as exc:
        http_status, message, _ = _classify_gemini_api_error(exc, model_name)
        raise QuizGenerationError(message, status_code=http_status) from exc
    except RAGPipelineError as exc:
        raise QuizGenerationError(str(exc), status_code=400) from exc

    context_text = format_context_for_prompt(chunks)
    max_attempts = 3
    retry_feedback = ""
    last_error: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        prompt = _build_quiz_prompt(context_text, retry_feedback=retry_feedback)
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3 if attempt == 1 else 0.2,
                    response_mime_type="application/json",
                    response_schema=GeneratedQuizSchema,
                ),
            )
            if not response.text:
                raise ValueError("Empty response returned from Gemini.")

            parsed = GeneratedQuizSchema.model_validate_json(response.text)
            _validate_quiz_quality(parsed)

            quiz_record = QuizRecord(
                quiz_id=f"quiz_{uuid.uuid4().hex[:12]}",
                document_id=document_id,
                filename=filename,
                questions=_to_stored_questions(parsed.questions),
            )
            get_state_store().save_quiz(quiz_record)
            return quiz_record

        except APIError as exc:
            last_error = exc
            http_status, message, should_retry = _classify_gemini_api_error(exc, model_name)
            logger.warning("Gemini APIError on attempt %d (%s): %s", attempt, http_status, exc)
            if should_retry and attempt < max_attempts:
                time.sleep(2 * attempt if http_status == 429 else 1)
                continue
            raise QuizGenerationError(message, status_code=http_status) from exc

        except (ValidationError, ValueError) as exc:
            last_error = exc
            retry_feedback = str(exc)
            logger.warning(
                "Quiz validation failed on attempt %d: %s", attempt, retry_feedback
            )

    raise QuizGenerationError(
        f"Failed to generate a valid 5-question quiz after {max_attempts} attempts: {last_error}",
        status_code=502,
    )
