from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.schemas.assistant import ChatQuestionRequest, CreateConversationRequest
from app.services.assistant_service import (
    ask_assistant,
    create_conversation,
    delete_conversation,
    list_conversations,
    list_messages,
)

assistant_bp = Blueprint("assistant", __name__)


def _require_json_dict() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a valid JSON object.")
    return body


@assistant_bp.post("/assistant/conversations")
@require_auth
def create_conv_route():
    payload = CreateConversationRequest.model_validate(_require_json_dict())
    conv = create_conversation(g.uid, payload.document_id, payload.title)
    return jsonify({"conversation": conv}), 201


@assistant_bp.get("/assistant/conversations")
@require_auth
def list_convs_route():
    return jsonify({"conversations": list_conversations(g.uid)})


@assistant_bp.delete("/assistant/conversations/<conv_id>")
@require_auth
def delete_conv_route(conv_id: str):
    delete_conversation(g.uid, conv_id)
    return jsonify({"deleted": True, "id": conv_id})


@assistant_bp.get("/assistant/conversations/<conv_id>/messages")
@require_auth
def list_messages_route(conv_id: str):
    return jsonify({"messages": list_messages(g.uid, conv_id)})


@assistant_bp.post("/assistant/conversations/<conv_id>/chat")
@require_auth
def chat_route(conv_id: str):
    payload = ChatQuestionRequest.model_validate(_require_json_dict())
    result = ask_assistant(g.uid, conv_id, payload.question)
    return jsonify(result), 201
