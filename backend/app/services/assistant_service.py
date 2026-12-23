import uuid
from datetime import datetime, timezone
from typing import Any

from app.extensions import ApiError, get_supabase_admin
from app.middleware.rate_limit import check_and_record_ai_usage
from app.services.groq_service import generate_json_completion
from app.services.rag_service import retrieve_relevant_chunks
from app.utils.prompts import UNTRUSTED_SYSTEM_GUARD

NOT_COVERED_MESSAGE = (
    "Your uploaded study materials do not appear to cover this question. "
    "Try rephrasing your question or uploading a document that includes this topic."
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_conversation(uid: str, conv_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("conversations")
        .select("*")
        .eq("id", conv_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "CONVERSATION_NOT_FOUND", "Conversation not found.")
    return rows[0]


def create_conversation(
    uid: str, document_id: str | None = None, title: str = ""
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    doc_title = "All Documents"

    if document_id:
        doc_res = (
            supabase.table("documents")
            .select("id, title, status")
            .eq("id", document_id)
            .eq("user_id", uid)
            .limit(1)
            .execute()
        )
        docs = doc_res.data or []
        if not docs:
            raise ApiError(404, "DOCUMENT_NOT_FOUND", "Selected document not found.")
        doc_title = docs[0].get("title", "Document")

    now = _utc_now_iso()
    conv_row = {
        "id": str(uuid.uuid4()),
        "user_id": uid,
        "document_id": document_id,
        "document_title": doc_title,
        "title": title.strip()[:120] or f"Chat: {doc_title}",
        "last_message_at": now,
        "created_at": now,
    }
    res = supabase.table("conversations").insert(conv_row).execute()
    return (res.data or [conv_row])[0]


def list_conversations(uid: str) -> list[dict[str, Any]]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("conversations")
        .select("*")
        .eq("user_id", uid)
        .order("last_message_at", desc=True)
        .execute()
    )
    return res.data or []


def delete_conversation(uid: str, conv_id: str) -> None:
    _get_owned_conversation(uid, conv_id)
    supabase = get_supabase_admin()
    supabase.table("conversations").delete().eq("id", conv_id).eq("user_id", uid).execute()


def list_messages(uid: str, conv_id: str) -> list[dict[str, Any]]:
    _get_owned_conversation(uid, conv_id)
    supabase = get_supabase_admin()
    res = (
        supabase.table("chat_messages")
        .select("*")
        .eq("conversation_id", conv_id)
        .eq("user_id", uid)
        .order("created_at", desc=False)
        .execute()
    )
    return res.data or []


def ask_assistant(uid: str, conv_id: str, question: str) -> dict[str, Any]:
    """Answer a student question using RAG over their uploaded documents (FR-04)."""
    conv = _get_owned_conversation(uid, conv_id)
    supabase = get_supabase_admin()
    now = _utc_now_iso()

    user_msg = {
        "id": str(uuid.uuid4()),
        "conversation_id": conv_id,
        "user_id": uid,
        "role": "user",
        "content": question.strip(),
        "grounded": True,
        "sources": [],
        "created_at": now,
    }
    supabase.table("chat_messages").insert(user_msg).execute()

    # Retrieve relevant chunks
    chunks = retrieve_relevant_chunks(
        uid=uid,
        query=question,
        document_id=conv.get("document_id"),
        top_k=6,
    )

    if not chunks:
        assistant_content = NOT_COVERED_MESSAGE
        grounded = False
        sources: list[dict[str, Any]] = []
    else:
        check_and_record_ai_usage(uid, "assistant/chat")

        history = list_messages(uid, conv_id)[-7:-1]  # last few turns excluding current
        history_text = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in history if m.get("content")
        )

        context_blocks = []
        for idx, chunk in enumerate(chunks, start=1):
            context_blocks.append(
                f"[Source {idx} | {chunk['document_title']} | Page {chunk['page_number']}]\n"
                f"{chunk['content']}"
            )
        context_str = "\n\n".join(context_blocks)

        prompt = (
            "Answer the student's question using ONLY the numbered sources inside <DOCUMENT_TEXT>. "
            'If the sources do not contain enough information to answer, set "covered": false '
            "and explain that the uploaded documents do not cover it.\n"
            'Return JSON: {"answer": string, "covered": boolean, "cited_sources": [int]}.\n\n'
            f"Recent conversation:\n{history_text or 'None'}\n\n"
            f"Student question: {question.strip()}\n\n"
            f"<DOCUMENT_TEXT>\n{context_str}\n</DOCUMENT_TEXT>"
        )

        ai_json = generate_json_completion(UNTRUSTED_SYSTEM_GUARD, prompt, temperature=0.1)
        covered = bool(ai_json.get("covered", True))
        answer = str(ai_json.get("answer") or "").strip()

        if not covered or not answer:
            assistant_content = answer or NOT_COVERED_MESSAGE
            grounded = False
            sources = []
        else:
            raw_indices = ai_json.get("cited_sources") or [1]
            valid_indices: list[int] = []
            for idx in raw_indices:
                if isinstance(idx, int) and 1 <= idx <= len(chunks) and idx not in valid_indices:
                    valid_indices.append(idx)
            if not valid_indices:
                valid_indices = [1]

            sources = [
                {
                    "document_id": chunks[i - 1]["document_id"],
                    "document_title": chunks[i - 1]["document_title"],
                    "page_number": chunks[i - 1]["page_number"],
                    "snippet": chunks[i - 1]["content"][:180],
                }
                for i in valid_indices
            ]
            assistant_content = answer
            grounded = True

    reply_msg = {
        "id": str(uuid.uuid4()),
        "conversation_id": conv_id,
        "user_id": uid,
        "role": "assistant",
        "content": assistant_content,
        "grounded": grounded,
        "sources": sources,
        "created_at": _utc_now_iso(),
    }
    supabase.table("chat_messages").insert(reply_msg).execute()
    supabase.table("conversations").update({"last_message_at": _utc_now_iso()}).eq(
        "id", conv_id
    ).eq("user_id", uid).execute()

    return {"user_message": user_msg, "assistant_message": reply_msg}
