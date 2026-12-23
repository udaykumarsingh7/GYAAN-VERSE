from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.schemas.quizzes import GenerateQuizRequest, SubmitQuizAttemptRequest
from app.services.quiz_service import (
    delete_quiz,
    generate_and_save_quiz,
    get_attempt,
    get_quiz,
    list_attempts,
    list_quizzes,
    start_attempt,
    submit_attempt,
)

quizzes_bp = Blueprint("quizzes", __name__)


def _require_json_dict() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a valid JSON object.")
    return body


@quizzes_bp.post("/quizzes/generate")
@require_auth
def generate_quiz_route():
    payload = GenerateQuizRequest.model_validate(_require_json_dict())
    quiz = generate_and_save_quiz(
        uid=g.uid,
        doc_id=payload.document_id,
        difficulty=payload.difficulty,
        question_count=payload.question_count,
        question_types=payload.question_types,
    )
    return jsonify({"quiz": quiz}), 201


@quizzes_bp.get("/quizzes")
@require_auth
def list_quizzes_route():
    return jsonify({"quizzes": list_quizzes(g.uid)})


@quizzes_bp.get("/quizzes/<quiz_id>")
@require_auth
def get_quiz_route(quiz_id: str):
    return jsonify({"quiz": get_quiz(g.uid, quiz_id)})


@quizzes_bp.delete("/quizzes/<quiz_id>")
@require_auth
def delete_quiz_route(quiz_id: str):
    delete_quiz(g.uid, quiz_id)
    return jsonify({"deleted": True, "id": quiz_id})


@quizzes_bp.post("/quizzes/<quiz_id>/attempts")
@require_auth
def start_attempt_route(quiz_id: str):
    attempt = start_attempt(g.uid, quiz_id)
    return jsonify({"attempt": attempt}), 201


@quizzes_bp.post("/attempts/<attempt_id>/submit")
@require_auth
def submit_attempt_route(attempt_id: str):
    payload = SubmitQuizAttemptRequest.model_validate(_require_json_dict())
    attempt = submit_attempt(g.uid, attempt_id, payload.answers, payload.duration_seconds)
    return jsonify({"attempt": attempt})


@quizzes_bp.get("/attempts")
@require_auth
def list_attempts_route():
    return jsonify({"attempts": list_attempts(g.uid)})


@quizzes_bp.get("/attempts/<attempt_id>")
@require_auth
def get_attempt_route(attempt_id: str):
    return jsonify({"attempt": get_attempt(g.uid, attempt_id)})
