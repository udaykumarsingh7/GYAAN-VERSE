from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.schemas.planner import (
    CreateTaskRequest,
    GenerateScheduleRequest,
    UpdateTaskRequest,
)
from app.services.planner_service import (
    create_task,
    delete_task,
    generate_personalized_schedule,
    get_recommendations,
    list_tasks,
    update_task,
)

planner_bp = Blueprint("planner", __name__)


def _require_json_dict() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a valid JSON object.")
    return body


@planner_bp.get("/planner/tasks")
@require_auth
def list_tasks_route():
    return jsonify(list_tasks(g.uid))


@planner_bp.post("/planner/tasks")
@require_auth
def create_task_route():
    payload = CreateTaskRequest.model_validate(_require_json_dict())
    task = create_task(g.uid, payload)
    return jsonify({"task": task}), 201


@planner_bp.patch("/planner/tasks/<task_id>")
@require_auth
def update_task_route(task_id: str):
    payload = UpdateTaskRequest.model_validate(_require_json_dict())
    task = update_task(g.uid, task_id, payload)
    return jsonify({"task": task})


@planner_bp.delete("/planner/tasks/<task_id>")
@require_auth
def delete_task_route(task_id: str):
    delete_task(g.uid, task_id)
    return jsonify({"deleted": True, "id": task_id})


@planner_bp.post("/planner/generate")
@require_auth
def generate_schedule_route():
    body = request.get_json(silent=True) or {}
    payload = GenerateScheduleRequest.model_validate(body)
    tasks = generate_personalized_schedule(
        uid=g.uid,
        days=payload.days,
        daily_minutes_override=payload.daily_minutes,
        start_date=payload.start_date,
    )
    return jsonify({"tasks": tasks, "generated_count": len(tasks)}), 201


@planner_bp.get("/planner/recommendations")
@require_auth
def recommendations_route():
    return jsonify(get_recommendations(g.uid))
