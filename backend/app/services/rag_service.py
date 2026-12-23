import math
import re
from collections import Counter
from typing import Any

from app.extensions import get_supabase_admin

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "please",
    "the",
    "this",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
    "you",
    "your",
}

MIN_RETRIEVAL_SCORE = 0.35


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def retrieve_relevant_chunks(
    uid: str,
    query: str,
    document_id: str | None = None,
    top_k: int = 6,
) -> list[dict[str, Any]]:
    """Retrieve top-k relevant chunks for a user query using BM25 scoring.

    Scoped strictly by user_id (and optional document_id).
    """
    query_terms = _tokenize(query)
    if not query_terms:
        return []

    supabase = get_supabase_admin()

    # Fetch user's ready documents so we can attach titles and ignore failed/processing docs
    doc_query = supabase.table("documents").select("id, title, status").eq("user_id", uid)
    if document_id:
        doc_query = doc_query.eq("id", document_id)
    docs_res = doc_query.execute()
    ready_docs = {
        d["id"]: d.get("title", "Document")
        for d in (docs_res.data or [])
        if d.get("status") == "ready"
    }
    if not ready_docs:
        return []

    chunk_query = (
        supabase.table("document_chunks")
        .select("id, document_id, chunk_index, page_number, content")
        .eq("user_id", uid)
    )
    if document_id:
        chunk_query = chunk_query.eq("document_id", document_id)

    chunks_res = chunk_query.execute()
    candidates = [c for c in (chunks_res.data or []) if c.get("document_id") in ready_docs]
    if not candidates:
        return []

    # BM25 scoring over candidate chunks
    doc_tokens = [_tokenize(c.get("content", "")) for c in candidates]
    num_docs = len(candidates)
    avgdl = sum(len(t) for t in doc_tokens) / max(1, num_docs)
    k1 = 1.5
    b = 0.75

    df: Counter[str] = Counter()
    for tokens in doc_tokens:
        for term in set(tokens):
            df[term] += 1

    scored: list[tuple[float, dict[str, Any]]] = []
    for chunk, tokens in zip(candidates, doc_tokens):
        if not tokens:
            continue
        tf = Counter(tokens)
        dl = len(tokens)
        score = 0.0
        for term in set(query_terms):
            if tf[term] == 0:
                continue
            idf = math.log(1 + (num_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf[term] + k1 * (1 - b + b * (dl / max(1.0, avgdl)))
            score += idf * (tf[term] * (k1 + 1)) / denom

        if score >= MIN_RETRIEVAL_SCORE:
            scored.append(
                (
                    score,
                    {
                        **chunk,
                        "document_title": ready_docs[chunk["document_id"]],
                        "score": round(score, 4),
                    },
                )
            )

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]
