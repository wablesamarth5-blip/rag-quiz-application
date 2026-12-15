# RAG Quiz Generator

An end-to-end **Retrieval-Augmented Generation (RAG)** web application that allows users to upload PDF documents, extract and chunk their contents, generate local vector embeddings, store them in **ChromaDB**, generate **5 multiple-choice questions** strictly grounded in the uploaded PDF using **Google Gemini**, attempt an interactive quiz, and receive automated server-side evaluation with explanations and page references.

---

## Features

- **Validated PDF Ingestion**: Drag-and-drop PDF upload with MIME type, extension, magic-byte (`%PDF-`), empty file, and file size validation, plus graceful handling of scanned/image-only PDFs.
- **Live Processing Pipeline Tracker**: Real-time status polling across all pipeline stages (`Waiting for upload`, `Uploading`, `Extracting text`, `Creating chunks`, `Generating embeddings`, `Storing in vector database`, `Processing completed`, `Error`).
- **Genuine RAG Pipeline**:
  - Extracts page-aware text with **PyMuPDF**.
  - Splits documents into overlapping semantic chunks via **LangChain Text Splitters** (`RecursiveCharacterTextSplitter`).
  - Generates normalized dense embeddings locally using **Sentence Transformers** (`all-MiniLM-L6-v2`).
  - Persists and queries embeddings in a local **ChromaDB** vector store.
  - Plans document-specific retrieval queries and retrieves top-matching chunks before prompting **Google Gemini**.
- **Strict Grounding & Validation**: Enforces structured JSON output via Pydantic schemas, validates exactly 5 unique MCQs with 4 distinct options each, and retries automatically on malformed outputs.
- **Secure Backend Answer Keys**: Correct answers and explanations are never exposed to the frontend prior to quiz submission. Quiz evaluation and scoring happen exclusively on the backend, with duplicate submission prevention.
- **Modern SaaS Dashboard**: Built with React, Vite, Tailwind CSS, Axios, and React Icons, featuring a responsive quiz interface, progress bar, green/red evaluation highlighting, explanations, and one-click quiz retakes.

---

## Technology Stack

### Frontend
- **React.js (Vite)**
- **Tailwind CSS**
- **Axios**
- **React Icons**

### Backend
- **Python 3.11+**
- **FastAPI** & **Uvicorn**
- **PyMuPDF (`fitz`)** for page-level PDF text extraction
- **LangChain Text Splitters** for overlapping semantic chunking
- **Sentence Transformers** (`sentence-transformers/all-MiniLM-L6-v2`) for local embeddings
- **ChromaDB** for local persistent vector storage and cosine similarity search
- **Google Gemini API (`google-genai`)** for structured MCQ generation
- **Pydantic & Pydantic Settings** for strict schema validation and configuration

---

## System Architecture

```text
┌──────────────────────┐       HTTP / JSON       ┌───────────────────────────────────┐
│   React + Vite UI    │ ◄─────────────────────► │         FastAPI Backend           │
│  (Tailwind + Axios)  │                         │                                   │
└──────────────────────┘                         │  1. Upload & Validation (/upload) │
                                                 │  2. PyMuPDF Extraction            │
                                                 │  3. Recursive Text Chunking       │
                                                 │  4. SentenceTransformer Embeddings│
                                                 │  5. ChromaDB Vector Persistence   │
                                                 │  6. RAG Query & Retrieval         │
                                                 │  7. Gemini Structured Generation  │
                                                 │  8. Server-side Answer Key Store  │
                                                 │  9. Quiz Evaluation (/submit-quiz)│
                                                 └───────────────┬───────────────────┘
                                                                 │
                                           ┌─────────────────────┴─────────────────────┐
                                           ▼                                           ▼
                                ┌────────────────────┐                      ┌─────────────────────────┐
                                │   Local ChromaDB   │                      │    Google Gemini API    │
                                │  (./chroma_db/)    │                      │ (gemini-3.5-flash-lite) │
                                └────────────────────┘                      └─────────────────────────┘
```

---

## RAG Workflow

1. **PDF Upload**: User uploads a `.pdf` file via `POST /api/upload`.
2. **Text Extraction**: PyMuPDF extracts text page-by-page while detecting encrypted, corrupted, or scanned image-only PDFs.
3. **Chunking**: `RecursiveCharacterTextSplitter` breaks text into overlapping chunks (`chunk_size=800`, `chunk_overlap=150`) tagged with `document_id`, `filename`, `page_number`, and `chunk_index`.
4. **Embedding & Vector Storage**: Sentence Transformers embeds every chunk and stores vectors + metadata in local ChromaDB.
5. **Query Planning & Retrieval**: On `POST /api/generate-quiz`, representative document chunks are sampled to generate 5 targeted retrieval queries, embedded, and matched against ChromaDB via cosine similarity (`document_id`-scoped).
6. **Quiz Generation**: Retrieved chunks with page citations are sent to Gemini with a strict Pydantic JSON response schema to produce 5 grounded MCQs.
7. **Quiz & Evaluation**: Public questions (without answers/explanations) are sent to the user. Upon `POST /api/submit-quiz`, the backend grades responses against the stored answer key and returns scores, highlighting flags, explanations, and source page references.

---

## Project Folder Structure

```text
rag-quiz-application/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx
│   │   │   ├── PdfUploadCard.jsx
│   │   │   ├── ProcessingStatusCard.jsx
│   │   │   └── QuizGenerationCard.jsx
│   │   ├── pages/
│   │   │   ├── HomePage.jsx
│   │   │   ├── QuizPage.jsx
│   │   │   └── ResultsPage.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   └── vite.config.js
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── models/
│   │   │   └── schemas.py
│   │   ├── routes/
│   │   │   ├── upload.py
│   │   │   ├── quiz.py
│   │   │   └── evaluation.py
│   │   └── services/
│   │       ├── document_store.py
│   │       ├── embedding_service.py
│   │       ├── pdf_processor.py
│   │       ├── quiz_generator.py
│   │       ├── rag_pipeline.py
│   │       ├── text_chunker.py
│   │       └── vector_store.py
│   ├── tests/
│   │   └── test_api_and_rag.py
│   ├── chroma_db/
│   ├── uploads/
│   ├── data/
│   ├── .env.example
│   └── requirements.txt
├── .gitignore
└── README.md
```

---

## Installation & Setup

### Prerequisites
- Python **3.11+**
- Node.js **18+** and npm
- A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

Install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Gemini API Configuration

Create `backend/.env` from the example file:
```bash
cp .env.example .env
```

Edit `backend/.env` and set your Gemini API key and supported model:
```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
CHROMA_DB_PATH=./chroma_db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
UPLOAD_DIR=./uploads
MAX_FILE_SIZE_MB=20
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

---

## How to Run the Project

1. **Start the FastAPI backend** (from `backend/` with `.venv` active):
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. **Start the React frontend** (from `frontend/`):
   ```bash
   npm run dev
   ```
3. Open your browser at `http://localhost:5173`.

> Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

### Running Backend Tests
```bash
cd backend
pytest -v
```

---

## API Documentation

Interactive Swagger docs are available at `http://127.0.0.1:8000/docs` when the backend is running.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns backend, ChromaDB connection, embedding model, and Gemini configuration status. |
| `POST` | `/api/upload` | Accepts `multipart/form-data` (`file`), validates PDF, and starts background processing. Returns `document_id`. |
| `GET` | `/api/status/{document_id}` | Returns live processing stage, progress percentage, page/word/chunk counts, and error details if any. |
| `POST` | `/api/generate-quiz` | Accepts `{"document_id": "..."}`, runs RAG retrieval + Gemini generation, stores answer key securely, and returns 5 questions without answers. |
| `POST` | `/api/submit-quiz` | Accepts `{"quiz_id": "...", "answers": {"<question_id>": "A"}}`, evaluates answers, prevents duplicate submissions, and returns detailed results & explanations. |

---

## Screenshots

> Add screenshots of the running application here after capturing them from your browser:
> - **Home Dashboard & PDF Upload** (`docs/screenshots/home-upload.png`)
> - **Live Processing Pipeline** (`docs/screenshots/processing-status.png`)
> - **Quiz Interface** (`docs/screenshots/quiz-page.png`)
> - **Results & Explanations** (`docs/screenshots/results-page.png`)

---

## Future Enhancements

- Optional OCR fallback (e.g., Tesseract) for scanned image-based PDFs
- Configurable quiz difficulty levels and question count
- Multi-document collections and quiz history persistence per user
- Export quiz results and study summaries as PDF or Markdown
