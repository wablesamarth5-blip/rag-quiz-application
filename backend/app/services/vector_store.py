from dataclasses import dataclass
import threading
from typing import Optional
import chromadb
from chromadb.api.models.Collection import Collection

from app.config import get_settings
from app.services.text_chunker import DocumentChunk


COLLECTION_NAME = "rag_quiz_documents"


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    page_number: int
    chunk_index: int
    filename: str
    distance: float


class VectorStore:
    """Local ChromaDB persistence and similarity retrieval wrapper."""

    def __init__(self, persist_directory: Optional[str] = None) -> None:
        settings = get_settings()
        db_path = persist_directory or str(settings.resolved_chroma_path)
        self._client = chromadb.PersistentClient(path=db_path)
        self._collection: Collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        self._lock = threading.Lock()

    def add_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> int:
        if not chunks:
            return 0

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [
            {
                "document_id": chunk.document_id,
                "filename": chunk.filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ]

        with self._lock:
            self._collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
        return len(chunks)

    def query_chunks(
        self,
        document_id: str,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        total_for_doc = self.count_document_chunks(document_id)
        if total_for_doc == 0:
            return []

        n_results = min(top_k, total_for_doc)
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where={"document_id": document_id},
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        retrieved: list[RetrievedChunk] = []
        for cid, text, meta, dist in zip(ids, docs, metas, dists):
            retrieved.append(
                RetrievedChunk(
                    chunk_id=cid,
                    text=text,
                    page_number=int(meta.get("page_number", 1)),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    filename=str(meta.get("filename", "")),
                    distance=float(dist) if dist is not None else 0.0,
                )
            )
        return retrieved

    def get_document_chunks(self, document_id: str) -> list[RetrievedChunk]:
        results = self._collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"],
        )
        ids = results.get("ids", [])
        docs = results.get("documents", [])
        metas = results.get("metadatas", [])

        chunks = [
            RetrievedChunk(
                chunk_id=cid,
                text=text,
                page_number=int(meta.get("page_number", 1)),
                chunk_index=int(meta.get("chunk_index", 0)),
                filename=str(meta.get("filename", "")),
                distance=0.0,
            )
            for cid, text, meta in zip(ids, docs, metas)
        ]
        chunks.sort(key=lambda c: (c.page_number, c.chunk_index))
        return chunks

    def count_document_chunks(self, document_id: str) -> int:
        results = self._collection.get(
            where={"document_id": document_id},
            include=[],
        )
        return len(results.get("ids", []))

    def total_chunks(self) -> int:
        return self._collection.count()

    def health_check(self) -> tuple[bool, int]:
        try:
            count = self._collection.count()
            return True, count
        except Exception:
            return False, 0


_vector_store: Optional[VectorStore] = None
_store_lock = threading.Lock()


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        with _store_lock:
            if _vector_store is None:
                _vector_store = VectorStore()
    return _vector_store
