from fastapi import APIRouter, HTTPException, status

from app.models.schemas import (
    QuestionEvaluation,
    SubmitQuizRequest,
    SubmitQuizResponse,
)
from app.services.document_store import get_state_store


router = APIRouter(prefix="/api", tags=["Evaluation"])


@router.post("/submit-quiz", response_model=SubmitQuizResponse)
def submit_quiz(payload: SubmitQuizRequest) -> SubmitQuizResponse:
    """Evaluate submitted quiz answers against the secure backend answer key."""
    state_store = get_state_store()
    quiz = state_store.get_quiz(payload.quiz_id)

    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quiz '{payload.quiz_id}' was not found.",
        )

    if quiz.submitted:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This quiz has already been submitted. Generate or retake a new quiz to try again.",
        )

    expected_ids = {q.question_id for q in quiz.questions}
    submitted_ids = set(payload.answers.keys())

    unexpected_ids = submitted_ids - expected_ids
    if unexpected_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Submitted answers contain invalid or unrelated question IDs.",
        )

    missing_ids = expected_ids - submitted_ids
    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please answer all 5 questions before submitting the quiz.",
        )

    evaluations: list[QuestionEvaluation] = []
    correct_count = 0

    for question in sorted(quiz.questions, key=lambda q: q.question_number):
        selected = payload.answers[question.question_id]
        is_correct = selected == question.correct_answer
        if is_correct:
            correct_count += 1
        evaluations.append(
            QuestionEvaluation(
                question_id=question.question_id,
                question_number=question.question_number,
                question=question.question,
                options=question.options,
                selected_answer=selected,
                correct_answer=question.correct_answer,
                is_correct=is_correct,
                explanation=question.explanation,
                reference=question.reference,
            )
        )

    updated_quiz = state_store.mark_quiz_submitted(quiz.quiz_id)
    total_questions = len(quiz.questions)
    incorrect_count = total_questions - correct_count
    percentage = round((correct_count / total_questions) * 100, 1)

    return SubmitQuizResponse(
        quiz_id=quiz.quiz_id,
        document_id=quiz.document_id,
        filename=quiz.filename,
        total_questions=total_questions,
        correct_answers=correct_count,
        incorrect_answers=incorrect_count,
        score_percentage=percentage,
        score_display=f"{correct_count}/{total_questions}",
        evaluations=evaluations,
        submitted_at=updated_quiz.submitted_at if updated_quiz and updated_quiz.submitted_at else "",
    )
