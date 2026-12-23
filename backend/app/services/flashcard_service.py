import uuid
from datetime import datetime, timezone
from typing import Any

from app.extensions import ApiError, get_supabase_admin
from app.middleware.rate_limit import check_and_record_ai_usage
from app.services.groq_service import generate_json_completion
from app.services.summary_service import combine_chunks_for_prompt, load_ready_document_chunks
from app.utils.prompts import UNTRUSTED_SYSTEM_GUARD, build_flashcards_prompt


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_and_save_flashcards(uid: str, doc_id: str, count: int = 10) -> dict[str, Any]:
    """Generate a flashcard deck from a ready document and persist it (FR-06)."""
    doc, chunks = load_ready_document_chunks(uid, doc_id)
    check_and_record_ai_usage(uid, "flashcards/generate")

    sections = combine_chunks_for_prompt(chunks)
    text_block = sections[0]
    prompt = build_flashcards_prompt(doc["title"], count, text_block)
    ai_json = generate_json_completion(UNTRUSTED_SYSTEM_GUARD, prompt, max_tokens=2500)

    raw_cards = ai_json.get("cards") or []
    if not isinstance(raw_cards, list) or len(raw_cards) == 0:
        raise ApiError(502, "AI_INVALID_OUTPUT", "AI did not return any flashcards. Please retry.")

    cards = []
    for idx, item in enumerate(raw_cards[:count]):
        if not isinstance(item, dict):
            continue
        q = str(item.get("question") or "").strip()
        a = str(item.get("answer") or "").strip()
        if not q or not a:
            continue
        cards.append(
            {
                "id": f"card-{idx + 1}",
                "question": q,
                "answer": a,
                "topic": str(item.get("topic") or doc["title"]).strip(),
                "mastered": False,
            }
        )

    if not cards:
        raise ApiError(502, "AI_INVALID_OUTPUT", "Generated flashcards were empty. Please retry.")

    deck_id = str(uuid.uuid4())
    title = str(ai_json.get("title") or f"{doc['title']} Flashcards")[:160]
    row = {
        "id": deck_id,
        "user_id": uid,
        "document_id": doc_id,
        "document_title": doc["title"],
        "title": title,
        "card_count": len(cards),
        "cards": cards,
        "created_at": _utc_now_iso(),
    }

    supabase = get_supabase_admin()
    res = supabase.table("flashcard_decks").insert(row).execute()
    supabase.table("activity_log").insert(
        {
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "activity_type": "flashcards_generated",
            "title": f"Generated {len(cards)} flashcards for {doc['title']}",
            "ref_id": deck_id,
            "created_at": _utc_now_iso(),
        }
    ).execute()

    return (res.data or [row])[0]


def list_flashcard_decks(uid: str) -> list[dict[str, Any]]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("flashcard_decks")
        .select("*")
        .eq("user_id", uid)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


def get_flashcard_deck(uid: str, deck_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("flashcard_decks")
        .select("*")
        .eq("id", deck_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "DECK_NOT_FOUND", "Flashcard deck not found.")
    return rows[0]


def toggle_card_mastery(uid: str, deck_id: str, card_id: str, mastered: bool) -> dict[str, Any]:
    deck = get_flashcard_deck(uid, deck_id)
    cards = deck.get("cards") or []
    found = False
    updated_cards = []
    for card in cards:
        if card.get("id") == card_id:
            found = True
            updated_cards.append({**card, "mastered": mastered})
        else:
            updated_cards.append(card)

    if not found:
        raise ApiError(404, "CARD_NOT_FOUND", "Flashcard not found in this deck.")

    supabase = get_supabase_admin()
    res = (
        supabase.table("flashcard_decks")
        .update({"cards": updated_cards})
        .eq("id", deck_id)
        .eq("user_id", uid)
        .execute()
    )
    return (res.data or [{**deck, "cards": updated_cards}])[0]


def delete_flashcard_deck(uid: str, deck_id: str) -> None:
    get_flashcard_deck(uid, deck_id)
    supabase = get_supabase_admin()
    supabase.table("flashcard_decks").delete().eq("id", deck_id).eq("user_id", uid).execute()
