import logging
import re
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.config import get_settings
from app.models.schemas import ProcessingStatus
from app.services.document_store import get_state_store
from app.services.embedding_service import get_embedding_service
from app.services.pdf_processor import PDFExtractionError, extract_text_from_pdf
from app.services.text_chunker import TextChunker
from app.services.vector_store import RetrievedChunk, get_vector_store


logger = logging.getLogger(__name__)


class RetrievalQueriesSchema(BaseModel):
    queries: list[str] = Field(..., min_length=3, max_length=6)


class RAGPipelineError(Exception):
    """Raised when RAG retrieval or document processing encounters an error."""


def process_document_pipeline(
    document_id: str,
    file_path_str: str,
    filename: str,
) -> None:
    """Execute PDF extraction, chunking, embedding, and ChromaDB storage."""
    from pathlib import Path

    settings = get_settings()
    state_store = get_state_store()
    embedding_service = get_embedding_service()
    vector_store = get_vector_store()
    file_path = Path(file_path_str)

    try:
        state_store.update_document(document_id, ProcessingStatus.EXTRACTING)
        extracted = extract_text_from_pdf(file_path)

        state_store.update_document(
            document_id,
            ProcessingStatus.CHUNKING,
            page_count=extracted.page_count,
            word_count=extracted.total_word_count,
        )
        chunker = TextChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        chunks = chunker.create_chunks(
            document_id=document_id,
            filename=filename,
            extracted=extracted,
        )
        if not chunks:
            raise PDFExtractionError(
                "No meaningful text chunks could be created from this PDF."
            )

        state_store.update_document(
            document_id,
            ProcessingStatus.EMBEDDING,
            page_count=extracted.page_count,
            chunk_count=len(chunks),
            word_count=extracted.total_word_count,
        )
        embeddings = embedding_service.embed_texts([chunk.text for chunk in chunks])

        state_store.update_document(
            document_id,
            ProcessingStatus.STORING,
            page_count=extracted.page_count,
            chunk_count=len(chunks),
            word_count=extracted.total_word_count,
        )
        vector_store.add_chunks(chunks=chunks, embeddings=embeddings)

        state_store.update_document(
            document_id,
            ProcessingStatus.COMPLETED,
            page_count=extracted.page_count,
            chunk_count=len(chunks),
            word_count=extracted.total_word_count,
        )
    except PDFExtractionError as exc:
        logger.warning("PDF extraction error for %s: %s", document_id, exc)
        state_store.update_document(
            document_id,
            ProcessingStatus.ERROR,
            error=str(exc),
        )
    except Exception as exc:
        logger.exception("Unexpected error processing document %s", document_id)
        state_store.update_document(
            document_id,
            ProcessingStatus.ERROR,
            error=f"Document processing failed: {exc}",
        )


def _sample_representative_chunks(
    all_chunks: list[RetrievedChunk], max_samples: int = 6
) -> list[RetrievedChunk]:
    if len(all_chunks) <= max_samples:
        return all_chunks
    step = (len(all_chunks) - 1) / (max_samples - 1)
    indices = sorted({round(i * step) for i in range(max_samples)})
    return [all_chunks[i] for i in indices]


def _derive_document_queries_heuristic(
    sample_chunks: list[RetrievedChunk],
) -> list[str]:
    """Derive search queries directly from document excerpts if query LLM call is unavailable."""
    queries: list[str] = []
    for chunk in sample_chunks:
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", chunk.text)
            if len(s.strip()) > 30
        ]
        if sentences:
            queries.append(sentences[0][:180])
        else:
            queries.append(chunk.text[:180])
    return queries[:5]


def generate_retrieval_queries(
    sample_chunks: list[RetrievedChunk],
    client: genai.Client,
    model_name: str,
) -> list[str]:
    """Use Gemini to generate diverse search queries grounded in document samples."""
    excerpt_text = "\n\n".join(
        f"[Page {chunk.page_number}] {chunk.text[:500]}"
        for chunk in sample_chunks
    )
    prompt = (
        "You are a retrieval query planner for a RAG quiz generator.\n"
        "Read the following excerpts from an uploaded PDF document and generate "
        "5 distinct, specific search queries that target different key concepts, "
        "definitions, facts, mechanisms, or examples in the document.\n"
        "Return ONLY valid JSON matching the schema.\n\n"
        f"DOCUMENT EXCERPTS:\n{excerpt_text}"
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=RetrievalQueriesSchema,
            ),
        )
        parsed = RetrievalQueriesSchema.model_validate_json(response.text)
        cleaned = [q.strip() for q in parsed.queries if q.strip()]
        if cleaned:
            return cleaned[:5]
    except APIError as exc:
        code = getattr(exc, "code", None)
        msg_upper = str(exc).upper()
        if code in (401, 403, 404) or "NOT_FOUND" in msg_upper or "API_KEY_INVALID" in msg_upper:
            raise
        logger.warning("Query generation fallback triggered after APIError: %s", exc)
    except Exception as exc:
        logger.warning("Query generation fallback triggered: %s", exc)

    return _derive_document_queries_heuristic(sample_chunks)


def retrieve_relevant_context(
    document_id: str,
    client: genai.Client,
    model_name: str,
    max_chunks: int = 12,
) -> tuple[list[RetrievedChunk], list[str]]:
    """Run query generation + vector similarity retrieval against ChromaDB."""
    vector_store = get_vector_store()
    embedding_service = get_embedding_service()

    all_doc_chunks = vector_store.get_document_chunks(document_id)
    if not all_doc_chunks:
        raise RAGPipelineError(
            "No vector chunks found in ChromaDB for this document."
        )

    samples = _sample_representative_chunks(all_doc_chunks, max_samples=6)
    queries = generate_retrieval_queries(samples, client=client, model_name=model_name)

    selected_by_id: dict[str, RetrievedChunk] = {}
    for query in queries:
        query_embedding = embedding_service.embed_query(query)
        hits = vector_store.query_chunks(
            document_id=document_id,
            query_embedding=query_embedding,
            top_k=3,
        )
        for hit in hits:
            if hit.chunk_id not in selected_by_id:
                selected_by_id[hit.chunk_id] = hit
            elif hit.distance < selected_by_id[hit.chunk_id].distance:
                selected_by_id[hit.chunk_id] = hit

    # Ensure broad coverage if the document is small or queries overlapped heavily
    if len(selected_by_id) < min(max_chunks, len(all_doc_chunks)):
        for chunk in samples:
            if chunk.chunk_id not in selected_by_id:
                selected_by_id[chunk.chunk_id] = chunk
            if len(selected_by_id) >= max_chunks:
                break

    retrieved_chunks = list(selected_by_id.values())[:max_chunks]
    retrieved_chunks.sort(key=lambda c: (c.page_number, c.chunk_index))
    return retrieved_chunks, queries


def format_context_for_prompt(chunks: list[RetrievedChunk]) -> str:
    sections = []
    for idx, chunk in enumerate(chunks, start=1):
        sections.append(
            f"[Context {idx} | Page {chunk.page_number} | Chunk {chunk.chunk_index}]\n"
            f"{chunk.text}"
        )
    return "\n\n---\n\n".join(sections)
