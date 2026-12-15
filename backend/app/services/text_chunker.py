from dataclasses import dataclass
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.services.pdf_processor import ExtractedDocument


@dataclass
class DocumentChunk:
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str


class TextChunker:
    """Splits extracted PDF pages into overlapping semantic chunks."""

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 150) -> None:
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
        )

    def create_chunks(
        self,
        document_id: str,
        filename: str,
        extracted: ExtractedDocument,
    ) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        global_idx = 0

        for page in extracted.pages:
            split_texts = self._splitter.split_text(page.text)
            for piece in split_texts:
                cleaned = piece.strip()
                if len(cleaned) < 25 and len(extracted.pages) > 1:
                    continue
                if not cleaned:
                    continue
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{document_id}_chunk_{global_idx}",
                        document_id=document_id,
                        filename=filename,
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=cleaned,
                    )
                )
                global_idx += 1

        if not chunks:
            for page in extracted.pages:
                if page.text.strip():
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{document_id}_chunk_{global_idx}",
                            document_id=document_id,
                            filename=filename,
                            page_number=page.page_number,
                            chunk_index=global_idx,
                            text=page.text.strip(),
                        )
                    )
                    global_idx += 1

        return chunks
