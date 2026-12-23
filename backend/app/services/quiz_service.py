import re
import uuid
from datetime import datetime, timezone
from typing import Any

from app.extensions import ApiError, get_supabase_admin
from app.middleware.rate_limit import check_and_record_ai_usage
from app.services.groq_service import generate_json_completion
from app.services.summary_service import combine_chunks_for_prompt, load_ready_document_chunks
from app.utils.prompts import UNTRUSTED_SYSTEM_GUARD


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", str(value or "").lower())).strip()


def _build_quiz_prompt(
    doc_title: str,
    difficulty: str,
    question_count: int,
    question_types: list[str],
    text_block: str,
) -> str:
    types_str = ", ".join(question_types)
    return (
        f"Document title: {doc_title}\n"
        f"Task: Generate exactly {question_count} college-level exam questions at '{difficulty}' difficulty.\n"
        f"Allowed question types: {types_str}.\n"
        "Rules:\n"
        "- For 'mcq': include 'options' (array of 4 distinct strings), 'correct_index' (0-3), and 'correct_answer' (matching option text).\n"
        "- For 'fill_blank': use '_____' in the question and provide 'correct_answer' (short exact phrase).\n"
        "- For 'short_answer': provide 'correct_answer' (concise model answer) and 'accepted_keywords' (list of 2-4 key terms).\n"
        "- Every question MUST include 'type', 'question', 'topic', and 'explanation'.\n"
        'Return JSON: {"title": string, "questions": [{"type": "mcq|fill_blank|short_answer", '
        '"question": string, "options": [string]?, "correct_index": int?, "correct_answer": string, '
        '"accepted_keywords": [string]?, "topic": string, "explanation": string}]}.\n\n'
        f"<DOCUMENT_TEXT>\n{text_block}\n</DOCUMENT_TEXT>"
    )


def generate_and_save_quiz(
    uid: str,
    doc_id: str,
    difficulty: str,
    question_count: int,
    question_types: list[str],
) -> dict[str, Any]:
    """Generate a quiz and store answer keys in a separate server-only table (FR-07)."""
    doc, chunks = load_ready_document_chunks(uid, doc_id)
    check_and_record_ai_usage(uid, "quizzes/generate")

    sections = combine_chunks_for_prompt(chunks)
    prompt = _build_quiz_prompt(
        doc["title"], difficulty, question_count, question_types, sections[0]
    )
    ai_json = generate_json_completion(UNTRUSTED_SYSTEM_GUARD, prompt, max_tokens=3200)

    raw_questions = ai_json.get("questions") or []
    if not isinstance(raw_questions, list) or len(raw_questions) == 0:
        raise ApiError(
            502, "AI_INVALID_OUTPUT", "AI did not return any quiz questions. Please retry."
        )

    safe_questions: list[dict[str, Any]] = []
    answer_key_map: dict[str, dict[str, Any]] = {}

    for idx, item in enumerate(raw_questions[:question_count]):
        if not isinstance(item, dict):
            continue
        q_type = str(item.get("type") or question_types[0]).strip()
        if q_type not in ("mcq", "fill_blank", "short_answer"):
            q_type = question_types[0]

        q_text = str(item.get("question") or "").strip()
        if not q_text:
            continue

        q_id = f"q-{idx + 1}"
        topic = str(item.get("topic") or doc["title"]).strip()[:100]
        explanation = str(
            item.get("explanation") or "Review the source document for details."
        ).strip()

        if q_type == "mcq":
            options = [str(opt).strip() for opt in (item.get("options") or []) if str(opt).strip()]
            if len(options) < 2:
                continue
            options = options[:4]
            try:
                correct_idx = int(item.get("correct_index", 0))
            except (TypeError, ValueError):
                correct_idx = 0
            if not (0 <= correct_idx < len(options)):
                correct_idx = 0
            correct_answer = options[correct_idx]

            safe_questions.append(
                {
                    "id": q_id,
                    "type": "mcq",
                    "question": q_text,
                    "options": options,
                    "topic": topic,
                    "points": 1,
                }
            )
            answer_key_map[q_id] = {
                "type": "mcq",
                "correct_index": correct_idx,
                "correct_answer": correct_answer,
                "explanation": explanation,
                "topic": topic,
            }
        else:
            correct_answer = str(item.get("correct_answer") or "").strip()
            if not correct_answer:
                continue
            keywords = [
                str(k).strip().lower()
                for k in (item.get("accepted_keywords") or [])
                if str(k).strip()
            ]
            safe_questions.append(
                {
                    "id": q_id,
                    "type": q_type,
                    "question": q_text,
                    "topic": topic,
                    "points": 1,
                }
            )
            answer_key_map[q_id] = {
                "type": q_type,
                "correct_answer": correct_answer,
                "accepted_keywords": keywords,
                "explanation": explanation,
                "topic": topic,
            }

    if not safe_questions:
        raise ApiError(
            502, "AI_INVALID_OUTPUT", "Generated quiz questions were invalid. Please retry."
        )

    quiz_id = str(uuid.uuid4())
    now = _utc_now_iso()
    title = str(ai_json.get("title") or f"{doc['title']} ({difficulty.title()} Quiz)")[:160]

    quiz_row = {
        "id": quiz_id,
        "user_id": uid,
        "document_id": doc_id,
        "document_title": doc["title"],
        "title": title,
        "difficulty": difficulty,
        "question_types": question_types,
        "question_count": len(safe_questions),
        "questions": safe_questions,
        "created_at": now,
    }
    key_row = {
        "quiz_id": quiz_id,
        "user_id": uid,
        "answers": answer_key_map,
        "created_at": now,
    }

    supabase = get_supabase_admin()
    res = supabase.table("quizzes").insert(quiz_row).execute()
    supabase.table("quiz_answer_keys").insert(key_row).execute()

    return (res.data or [quiz_row])[0]


def list_quizzes(uid: str) -> list[dict[str, Any]]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("quizzes")
        .select("*")
        .eq("user_id", uid)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


def get_quiz(uid: str, quiz_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("quizzes")
        .select("*")
        .eq("id", quiz_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "QUIZ_NOT_FOUND", "Quiz not found.")
    return rows[0]


def delete_quiz(uid: str, quiz_id: str) -> None:
    get_quiz(uid, quiz_id)
    supabase = get_supabase_admin()
    supabase.table("quizzes").delete().eq("id", quiz_id).eq("user_id", uid).execute()


def start_attempt(uid: str, quiz_id: str) -> dict[str, Any]:
    quiz = get_quiz(uid, quiz_id)
    attempt_id = str(uuid.uuid4())
    now = _utc_now_iso()
    attempt_row = {
        "id": attempt_id,
        "user_id": uid,
        "quiz_id": quiz_id,
        "quiz_title": quiz["title"],
        "difficulty": quiz["difficulty"],
        "status": "in_progress",
        "score": 0,
        "max_score": quiz["question_count"],
        "percentage": 0,
        "duration_seconds": 0,
        "responses": [],
        "weak_topics": [],
        "started_at": now,
        "submitted_at": None,
    }
    supabase = get_supabase_admin()
    res = supabase.table("quiz_attempts").insert(attempt_row).execute()
    return (res.data or [attempt_row])[0]


def _grade_single_question(
    question: dict[str, Any], key: dict[str, Any], user_answer: Any
) -> tuple[bool, float]:
    """Grade MCQ, fill-in-the-blank, or short answer deterministically."""
    if user_answer is None or str(user_answer).strip() == "":
        return False, 0.0

    q_type = question.get("type", "mcq")
    if q_type == "mcq":
        try:
            selected_idx = int(user_answer)
            is_correct = selected_idx == int(key.get("correct_index", -1))
        except (TypeError, ValueError):
            is_correct = _normalize_text(user_answer) == _normalize_text(key.get("correct_answer"))
        return is_correct, 1.0 if is_correct else 0.0

    if q_type == "fill_blank":
        is_correct = _normalize_text(user_answer) == _normalize_text(key.get("correct_answer"))
        return is_correct, 1.0 if is_correct else 0.0

    # short_answer: evaluate by keyword coverage or normalized substring match
    norm_user = _normalize_text(user_answer)
    norm_model = _normalize_text(key.get("correct_answer"))
    if norm_user == norm_model or (norm_model and norm_model in norm_user):
        return True, 1.0

    keywords = [
        _normalize_text(k) for k in (key.get("accepted_keywords") or []) if _normalize_text(k)
    ]
    if keywords:
        matched = sum(1 for kw in keywords if kw in norm_user)
        ratio = matched / len(keywords)
        if ratio >= 0.5:
            return True, 1.0
        return False, 0.0

    # Fallback token overlap if no keywords provided
    model_tokens = set(norm_model.split())
    user_tokens = set(norm_user.split())
    if model_tokens and len(model_tokens & user_tokens) / len(model_tokens) >= 0.5:
        return True, 1.0
    return False, 0.0


def submit_attempt(
    uid: str, attempt_id: str, answers: dict[str, Any], duration_seconds: int = 0
) -> dict[str, Any]:
    """Score a quiz attempt on the server and block double-submission (FR-07)."""
    supabase = get_supabase_admin()
    att_res = (
        supabase.table("quiz_attempts")
        .select("*")
        .eq("id", attempt_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    attempts = att_res.data or []
    if not attempts:
        raise ApiError(404, "ATTEMPT_NOT_FOUND", "Quiz attempt not found.")

    attempt = attempts[0]
    if attempt.get("status") == "submitted":
        raise ApiError(409, "ALREADY_SUBMITTED", "This quiz attempt has already been submitted.")

    quiz = get_quiz(uid, attempt["quiz_id"])
    key_res = (
        supabase.table("quiz_answer_keys")
        .select("*")
        .eq("quiz_id", quiz["id"])
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    key_rows = key_res.data or []
    if not key_rows:
        raise ApiError(500, "ANSWER_KEY_MISSING", "Answer key for this quiz could not be found.")

    answer_keys = key_rows[0].get("answers") or {}
    questions = quiz.get("questions") or []

    total_score = 0.0
    max_score = float(len(questions))
    responses: list[dict[str, Any]] = []
    topic_counts: dict[str, list[int]] = {}  # topic -> [correct, total]

    for question in questions:
        q_id = question["id"]
        key = answer_keys.get(q_id, {})
        topic = question.get("topic") or "General"
        user_ans = answers.get(q_id)

        is_correct, awarded = _grade_single_question(question, key, user_ans)
        total_score += awarded

        counts = topic_counts.setdefault(topic, [0, 0])
        counts[1] += 1
        if is_correct:
            counts[0] += 1

        display_user_answer = user_ans
        if question.get("type") == "mcq" and user_ans is not None:
            try:
                idx = int(user_ans)
                opts = question.get("options") or []
                if 0 <= idx < len(opts):
                    display_user_answer = opts[idx]
            except (TypeError, ValueError):
                pass

        responses.append(
            {
                "question_id": q_id,
                "type": question.get("type"),
                "question": question.get("question"),
                "topic": topic,
                "user_answer": display_user_answer if display_user_answer is not None else "",
                "correct_answer": key.get("correct_answer", ""),
                "is_correct": is_correct,
                "score_awarded": awarded,
                "explanation": key.get("explanation", ""),
            }
        )

    percentage = round((total_score / max_score) * 100, 1) if max_score > 0 else 0.0
    weak_topics = [
        topic
        for topic, (correct, total) in topic_counts.items()
        if total > 0 and (correct / total) < 0.6
    ]

    now = _utc_now_iso()
    updates = {
        "status": "submitted",
        "score": total_score,
        "max_score": max_score,
        "percentage": percentage,
        "duration_seconds": duration_seconds,
        "responses": responses,
        "weak_topics": weak_topics,
        "submitted_at": now,
    }
    res = (
        supabase.table("quiz_attempts")
        .update(updates)
        .eq("id", attempt_id)
        .eq("user_id", uid)
        .execute()
    )

    supabase.table("activity_log").insert(
        {
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "activity_type": "quiz_completed",
            "title": f"Completed {quiz['title']} ({percentage}%)",
            "ref_id": attempt_id,
            "created_at": now,
        }
    ).execute()

    return (res.data or [{**attempt, **updates}])[0]


def list_attempts(uid: str) -> list[dict[str, Any]]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("quiz_attempts")
        .select("*")
        .eq("user_id", uid)
        .order("started_at", desc=True)
        .execute()
    )
    return res.data or []


def get_attempt(uid: str, attempt_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("quiz_attempts")
        .select("*")
        .eq("id", attempt_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "ATTEMPT_NOT_FOUND", "Quiz attempt not found.")
    return rows[0]
