import json
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import patch

import fitz
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.embedding_service import get_embedding_service
from app.services.vector_store import get_vector_store


def _build_sample_pdf(path: Path, pages_text: list[str]) -> Path:
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_textbox(fitz.Rect(72, 72, 540, 720), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path


def _build_blank_pdf(path: Path) -> Path:
    doc = fitz.open()
    doc.new_page()
    doc.save(str(path))
    doc.close()
    return path


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CHROMA_DB_PATH", str(tmp_path / "chroma_db"))
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", "test_mock_key"))

    # Reset cached singletons so each test run uses isolated temp directories
    from app import config
    from app.services import document_store, vector_store

    config.get_settings.cache_clear()
    document_store._state_store = None
    vector_store._vector_store = None

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["vector_db_status"] == "connected"


def test_reject_invalid_uploads(client: TestClient):
    # Non-PDF extension
    resp = client.post(
        "/api/upload",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert resp.status_code == 400

    # Empty PDF
    resp = client.post(
        "/api/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert resp.status_code == 400

    # Fake PDF bytes
    resp = client.post(
        "/api/upload",
        files={"file": ("fake.pdf", b"not a real pdf binary", "application/pdf")},
    )
    assert resp.status_code == 400


def test_scanned_pdf_graceful_error(client: TestClient, tmp_path: Path):
    blank_pdf = _build_blank_pdf(tmp_path / "scanned.pdf")
    with blank_pdf.open("rb") as f:
        resp = client.post(
            "/api/upload",
            files={"file": ("scanned.pdf", f, "application/pdf")},
        )
    assert resp.status_code == 200
    doc_id = resp.json()["document_id"]

    status_data = None
    for _ in range(30):
        status_resp = client.get(f"/api/status/{doc_id}")
        assert status_resp.status_code == 200
        status_data = status_resp.json()
        if status_data["status"] in ("Processing completed", "Error"):
            break
        time.sleep(0.1)

    assert status_data is not None
    assert status_data["status"] == "Error"
    assert "No extractable text" in status_data["error"]

    quiz_resp = client.post("/api/generate-quiz", json={"document_id": doc_id})
    assert quiz_resp.status_code == 400


def test_full_rag_upload_retrieval_quiz_and_evaluation(client: TestClient, tmp_path: Path):
    sample_pages = [
        (
            "Chapter 1: Photosynthesis Overview.\n"
            "Photosynthesis is the biological process by which green plants, algae, and certain bacteria "
            "convert light energy into chemical energy stored in glucose. It primarily takes place in "
            "chloroplasts using the green pigment chlorophyll, which absorbs red and blue wavelengths."
        ),
        (
            "Chapter 2: Light-Dependent Reactions and Calvin Cycle.\n"
            "The light-dependent reactions occur in the thylakoid membranes and produce ATP and NADPH "
            "while releasing oxygen gas as a byproduct of water photolysis. Next, the Calvin cycle "
            "takes place in the stroma and uses ATP and NADPH to fix carbon dioxide into sugars."
        ),
        (
            "Chapter 3: Factors Affecting Photosynthesis.\n"
            "Key environmental factors influencing the rate of photosynthesis include light intensity, "
            "carbon dioxide concentration, and ambient temperature. Water availability also regulates "
            "stomatal opening, affecting carbon dioxide uptake."
        ),
    ]
    pdf_path = _build_sample_pdf(tmp_path / "photosynthesis.pdf", sample_pages)

    with pdf_path.open("rb") as f:
        upload_resp = client.post(
            "/api/upload",
            files={"file": ("photosynthesis.pdf", f, "application/pdf")},
        )
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["document_id"]

    # Poll until vector indexing completes
    status_data = None
    for _ in range(120):
        s_resp = client.get(f"/api/status/{doc_id}")
        assert s_resp.status_code == 200
        status_data = s_resp.json()
        if status_data["status"] in ("Processing completed", "Error"):
            break
        time.sleep(0.2)

    assert status_data is not None
    assert status_data["status"] == "Processing completed", status_data.get("error")
    assert status_data["page_count"] == 3
    assert status_data["chunk_count"] >= 3
    assert status_data["word_count"] > 50

    # Verify real embeddings and ChromaDB retrieval
    query_vec = get_embedding_service().embed_query("Where does the Calvin cycle occur?")
    hits = get_vector_store().query_chunks(document_id=doc_id, query_embedding=query_vec, top_k=2)
    assert len(hits) >= 1
    assert any("Calvin cycle" in hit.text and "stroma" in hit.text for hit in hits)

    # Simulated structured Gemini responses (query planner + 5-MCQ quiz)
    fake_queries_json = json.dumps(
        {
            "queries": [
                "photosynthesis chloroplasts chlorophyll light energy",
                "light-dependent reactions thylakoid ATP NADPH oxygen",
                "Calvin cycle stroma carbon dioxide glucose",
                "environmental factors light intensity temperature",
                "stomatal opening water availability carbon dioxide",
            ]
        }
    )
    fake_quiz_json = json.dumps(
        {
            "questions": [
                {
                    "question": "Which organelle is the primary site of photosynthesis in green plants?",
                    "option_a": "Mitochondria",
                    "option_b": "Chloroplasts",
                    "option_c": "Ribosomes",
                    "option_d": "Golgi apparatus",
                    "correct_answer": "B",
                    "explanation": "Photosynthesis primarily takes place in chloroplasts using chlorophyll.",
                    "reference": "Page 1",
                },
                {
                    "question": "Where do the light-dependent reactions of photosynthesis occur?",
                    "option_a": "Thylakoid membranes",
                    "option_b": "Cell nucleus",
                    "option_c": "Cytoplasm",
                    "option_d": "Cell wall",
                    "correct_answer": "A",
                    "explanation": "The light-dependent reactions occur in the thylakoid membranes.",
                    "reference": "Page 2",
                },
                {
                    "question": "Which gas is released as a byproduct of water photolysis during light-dependent reactions?",
                    "option_a": "Nitrogen",
                    "option_b": "Methane",
                    "option_c": "Oxygen",
                    "option_d": "Carbon monoxide",
                    "correct_answer": "C",
                    "explanation": "Light-dependent reactions release oxygen gas from water photolysis.",
                    "reference": "Page 2",
                },
                {
                    "question": "In which part of the chloroplast does the Calvin cycle fix carbon dioxide?",
                    "option_a": "Vacuole",
                    "option_b": "Stroma",
                    "option_c": "Cristae",
                    "option_d": "Outer membrane",
                    "correct_answer": "B",
                    "explanation": "The Calvin cycle takes place in the stroma using ATP and NADPH.",
                    "reference": "Page 2",
                },
                {
                    "question": "What regulates stomatal opening and thereby affects carbon dioxide uptake?",
                    "option_a": "Soil salinity",
                    "option_b": "Wind velocity",
                    "option_c": "Atmospheric nitrogen",
                    "option_d": "Water availability",
                    "correct_answer": "D",
                    "explanation": "Water availability regulates stomatal opening, affecting CO2 uptake.",
                    "reference": "Page 3",
                },
            ]
        }
    )

    class _FakeModels:
        def __init__(self):
            self.calls = 0

        def generate_content(self, model, contents, config):
            self.calls += 1
            if self.calls == 1:
                return SimpleNamespace(text=fake_queries_json)
            return SimpleNamespace(text=fake_quiz_json)

    class _FakeClient:
        def __init__(self, api_key):
            self.models = _FakeModels()

    with patch("app.services.quiz_generator.genai.Client", _FakeClient):
        quiz_resp = client.post("/api/generate-quiz", json={"document_id": doc_id})

    assert quiz_resp.status_code == 200
    quiz_data = quiz_resp.json()
    assert quiz_data["total_questions"] == 5
    assert len(quiz_data["questions"]) == 5

    # Ensure answer keys & explanations are NEVER leaked before submission
    for q in quiz_data["questions"]:
        assert set(q["options"].keys()) == {"A", "B", "C", "D"}
        assert "correct_answer" not in q
        assert "explanation" not in q

    quiz_id = quiz_data["quiz_id"]
    q_ids = [q["question_id"] for q in quiz_data["questions"]]

    # Reject unrelated question IDs
    bad_submit = client.post(
        "/api/submit-quiz",
        json={"quiz_id": quiz_id, "answers": {"wrong_id": "A"}},
    )
    assert bad_submit.status_code == 400

    # Reject incomplete answers
    partial_submit = client.post(
        "/api/submit-quiz",
        json={"quiz_id": quiz_id, "answers": {q_ids[0]: "B"}},
    )
    assert partial_submit.status_code == 400

    # Submit 4 correct + 1 incorrect (expected 4/5 = 80.0%)
    submitted_answers = {
        q_ids[0]: "B",  # correct
        q_ids[1]: "A",  # correct
        q_ids[2]: "C",  # correct
        q_ids[3]: "B",  # correct
        q_ids[4]: "A",  # incorrect (correct is D)
    }
    eval_resp = client.post(
        "/api/submit-quiz",
        json={"quiz_id": quiz_id, "answers": submitted_answers},
    )
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert eval_data["total_questions"] == 5
    assert eval_data["correct_answers"] == 4
    assert eval_data["incorrect_answers"] == 1
    assert eval_data["score_percentage"] == 80.0
    assert eval_data["score_display"] == "4/5"
    assert len(eval_data["evaluations"]) == 5
    assert eval_data["evaluations"][4]["is_correct"] is False
    assert eval_data["evaluations"][4]["correct_answer"] == "D"
    assert eval_data["evaluations"][4]["explanation"]

    # Prevent multiple submissions for the same quiz_id
    dup_resp = client.post(
        "/api/submit-quiz",
        json={"quiz_id": quiz_id, "answers": submitted_answers},
    )
    assert dup_resp.status_code == 409


def test_gemini_api_error_classification():
    from google.genai.errors import APIError
    from app.services.quiz_generator import _classify_gemini_api_error

    err_404 = APIError(404, {"error": {"message": "Model not found"}})
    status_404, msg_404, retry_404 = _classify_gemini_api_error(err_404, "gemini-3.5-flash-lite")
    assert status_404 == 404
    assert retry_404 is False
    assert "404" in msg_404

    err_429 = APIError(429, {"error": {"message": "RESOURCE_EXHAUSTED"}})
    status_429, msg_429, retry_429 = _classify_gemini_api_error(err_429, "gemini-3.5-flash-lite")
    assert status_429 == 429
    assert retry_429 is True
    assert "429" in msg_429

    err_500 = APIError(500, {"error": {"message": "INTERNAL"}})
    status_500, msg_500, retry_500 = _classify_gemini_api_error(err_500, "gemini-3.5-flash-lite")
    assert status_500 == 500
    assert retry_500 is True
    assert "500" in msg_500
