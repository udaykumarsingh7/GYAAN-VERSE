from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.schemas.study_materials import (
    GenerateFlashcardsRequest,
    GenerateSummaryRequest,
    ToggleCardMasteryRequest,
)
from app.services.flashcard_service import (
    delete_flashcard_deck,
    generate_and_save_flashcards,
    get_flashcard_deck,
    list_flashcard_decks,
    toggle_card_mastery,
)
from app.services.summary_service import (
    delete_summary,
    generate_and_save_summary,
    get_summary,
    list_summaries,
)

study_materials_bp = Blueprint("study_materials", __name__)


def _require_json_dict() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a valid JSON object.")
    return body


@study_materials_bp.post("/summaries/generate")
@require_auth
def generate_summary_route():
    payload = GenerateSummaryRequest.model_validate(_require_json_dict())
    summary = generate_and_save_summary(g.uid, payload.document_id, payload.summary_type)
    return jsonify({"summary": summary}), 201


@study_materials_bp.get("/summaries")
@require_auth
def list_summaries_route():
    return jsonify({"summaries": list_summaries(g.uid)})


@study_materials_bp.get("/summaries/<summary_id>")
@require_auth
def get_summary_route(summary_id: str):
    return jsonify({"summary": get_summary(g.uid, summary_id)})


@study_materials_bp.delete("/summaries/<summary_id>")
@require_auth
def delete_summary_route(summary_id: str):
    delete_summary(g.uid, summary_id)
    return jsonify({"deleted": True, "id": summary_id})


@study_materials_bp.post("/flashcards/generate")
@require_auth
def generate_flashcards_route():
    payload = GenerateFlashcardsRequest.model_validate(_require_json_dict())
    deck = generate_and_save_flashcards(g.uid, payload.document_id, payload.count)
    return jsonify({"deck": deck}), 201


@study_materials_bp.get("/flashcards")
@require_auth
def list_flashcards_route():
    return jsonify({"decks": list_flashcard_decks(g.uid)})


@study_materials_bp.get("/flashcards/<deck_id>")
@require_auth
def get_flashcard_deck_route(deck_id: str):
    return jsonify({"deck": get_flashcard_deck(g.uid, deck_id)})


@study_materials_bp.patch("/flashcards/<deck_id>")
@require_auth
def patch_flashcard_mastery_route(deck_id: str):
    payload = ToggleCardMasteryRequest.model_validate(_require_json_dict())
    deck = toggle_card_mastery(g.uid, deck_id, payload.card_id, payload.mastered)
    return jsonify({"deck": deck})


@study_materials_bp.delete("/flashcards/<deck_id>")
@require_auth
def delete_flashcard_deck_route(deck_id: str):
    delete_flashcard_deck(g.uid, deck_id)
    return jsonify({"deleted": True, "id": deck_id})
