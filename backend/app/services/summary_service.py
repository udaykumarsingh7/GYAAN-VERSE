import uuid
from datetime import datetime, timezone
from typing import Any

from app.extensions import ApiError, get_supabase_admin
from app.middleware.rate_limit import check_and_record_ai_usage
from app.services.groq_service import generate_json_completion
from app.utils.prompts import UNTRUSTED_SYSTEM_GUARD, build_summary_prompt

MAX_WORDS_PER_CALL = 3500


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_ready_document_chunks(
    uid: str, doc_id: str
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Verify document ownership & ready status, then return ordered chunks."""
    supabase = get_supabase_admin()
    doc_res = (
        supabase.table("documents")
        .select("*")
        .eq("id", doc_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    docs = doc_res.data or []
    if not docs:
        raise ApiError(404, "DOCUMENT_NOT_FOUND", "Document not found.")

    doc = docs[0]
    if doc.get("status") != "ready":
        raise ApiError(
            400,
            "DOCUMENT_NOT_READY",
            "Document is not ready yet. Wait for processing or retry extraction.",
        )

    chunks_res = (
        supabase.table("document_chunks")
        .select("chunk_index, page_number, content")
        .eq("document_id", doc_id)
        .eq("user_id", uid)
        .order("chunk_index", desc=False)
        .execute()
    )
    chunks = chunks_res.data or []
    if not chunks:
        raise ApiError(400, "NO_DOCUMENT_TEXT", "No extracted text is available for this document.")
    return doc, chunks


def combine_chunks_for_prompt(chunks: list[dict[str, Any]]) -> list[str]:
    """Group chunks into sections <= MAX_WORDS_PER_CALL for safe map-reduce prompting."""
    sections: list[str] = []
    current_parts: list[str] = []
    current_words = 0

    for chunk in chunks:
        text = f"[Page {chunk.get('page_number', 1)}] {chunk.get('content', '')}"
        words = len(text.split())
        if current_parts and current_words + words > MAX_WORDS_PER_CALL:
            sections.append("\n\n".join(current_parts))
            current_parts = [text]
            current_words = words
        else:
            current_parts.append(text)
            current_words += words

    if current_parts:
        sections.append("\n\n".join(current_parts))
    return sections


def generate_and_save_summary(uid: str, doc_id: str, summary_type: str) -> dict[str, Any]:
    """Generate structured study notes from a ready document and persist them (FR-05)."""
    doc, chunks = load_ready_document_chunks(uid, doc_id)
    check_and_record_ai_usage(uid, "summaries/generate")

    sections = combine_chunks_for_prompt(chunks)
    if len(sections) == 1:
        prompt = build_summary_prompt(summary_type, doc["title"], sections[0])
        ai_content = generate_json_completion(UNTRUSTED_SYSTEM_GUARD, prompt)
    else:
        # Map-reduce for long documents: condense each section first, then merge
        section_notes: list[str] = []
        for idx, section_text in enumerate(sections, start=1):
            map_prompt = build_summary_prompt(
                "key_points", f"{doc['title']} (Part {idx})", section_text
            )
            part_json = generate_json_completion(UNTRUSTED_SYSTEM_GUARD, map_prompt)
            points = part_json.get("key_points") or [str(part_json)]
            section_notes.append(f"Part {idx}:\n" + "\n".join(f"- {p}" for p in points))

        merged_text = "\n\n".join(section_notes)
        reduce_prompt = build_summary_prompt(summary_type, doc["title"], merged_text)
        ai_content = generate_json_completion(UNTRUSTED_SYSTEM_GUARD, reduce_prompt)

    summary_id = str(uuid.uuid4())
    title = str(
        ai_content.get("title") or f"{doc['title']} — {summary_type.replace('_', ' ').title()}"
    )
    row = {
        "id": summary_id,
        "user_id": uid,
        "document_id": doc_id,
        "document_title": doc["title"],
        "title": title[:160],
        "summary_type": summary_type,
        "content": ai_content,
        "created_at": _utc_now_iso(),
    }

    supabase = get_supabase_admin()
    res = supabase.table("summaries").insert(row).execute()
    supabase.table("activity_log").insert(
        {
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "activity_type": "summary_generated",
            "title": f"Generated {summary_type.replace('_', ' ')} for {doc['title']}",
            "ref_id": summary_id,
            "created_at": _utc_now_iso(),
        }
    ).execute()

    return (res.data or [row])[0]


def list_summaries(uid: str) -> list[dict[str, Any]]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("summaries")
        .select("*")
        .eq("user_id", uid)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


def get_summary(uid: str, summary_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("summaries")
        .select("*")
        .eq("id", summary_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "SUMMARY_NOT_FOUND", "Summary not found.")
    return rows[0]


def delete_summary(uid: str, summary_id: str) -> None:
    get_summary(uid, summary_id)
    supabase = get_supabase_admin()
    supabase.table("summaries").delete().eq("id", summary_id).eq("user_id", uid).execute()
