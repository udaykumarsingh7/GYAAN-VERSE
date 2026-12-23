import uuid
from datetime import datetime, timezone
from typing import Any

from flask import current_app

from app.extensions import ApiError, get_supabase_admin
from app.services.pdf_service import (
    PdfExtractionError,
    extract_and_chunk_pdf,
    sanitize_filename,
)
from app.services.storage_service import (
    create_signed_view_url,
    delete_pdf_from_storage,
    download_pdf_from_storage,
    upload_pdf_to_storage,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(uid: str, doc_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("documents")
        .select("*")
        .eq("id", doc_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "DOCUMENT_NOT_FOUND", "Document not found.")
    return rows[0]


def list_documents(uid: str) -> list[dict[str, Any]]:
    """List all documents owned by the authenticated student."""
    supabase = get_supabase_admin()
    res = (
        supabase.table("documents")
        .select("*")
        .eq("user_id", uid)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


def get_document(uid: str, doc_id: str) -> dict[str, Any]:
    return _get_owned_document(uid, doc_id)


def _process_and_store_chunks(
    uid: str, doc_id: str, title: str, file_bytes: bytes
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    max_pages = int(current_app.config.get("MAX_PDF_PAGES", 200))

    try:
        page_count, chunks = extract_and_chunk_pdf(file_bytes, max_pages=max_pages)
    except PdfExtractionError as exc:
        res = (
            supabase.table("documents")
            .update(
                {
                    "status": "failed",
                    "error_message": str(exc),
                    "updated_at": _utc_now_iso(),
                }
            )
            .eq("id", doc_id)
            .eq("user_id", uid)
            .execute()
        )
        return (res.data or [_get_owned_document(uid, doc_id)])[0]

    # Clear old chunks if retrying
    supabase.table("document_chunks").delete().eq("document_id", doc_id).eq(
        "user_id", uid
    ).execute()

    chunk_rows = [
        {
            "id": str(uuid.uuid4()),
            "document_id": doc_id,
            "user_id": uid,
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "content": c.content,
            "token_count": c.token_count,
            "created_at": _utc_now_iso(),
        }
        for c in chunks
    ]
    if chunk_rows:
        supabase.table("document_chunks").insert(chunk_rows).execute()

    res = (
        supabase.table("documents")
        .update(
            {
                "status": "ready",
                "page_count": page_count,
                "error_message": None,
                "updated_at": _utc_now_iso(),
            }
        )
        .eq("id", doc_id)
        .eq("user_id", uid)
        .execute()
    )

    supabase.table("activity_log").insert(
        {
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "activity_type": "document_uploaded",
            "title": f"Uploaded {title}",
            "ref_id": doc_id,
            "created_at": _utc_now_iso(),
        }
    ).execute()

    return (res.data or [_get_owned_document(uid, doc_id)])[0]


def upload_document(
    uid: str,
    raw_filename: str,
    content_type: str,
    file_bytes: bytes,
    custom_title: str = "",
) -> dict[str, Any]:
    """Validate, store in Supabase Storage, extract text, and chunk a PDF (FR-03)."""
    if not raw_filename.lower().endswith(".pdf"):
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Only PDF files are supported.")
    if content_type and content_type not in ("application/pdf", "application/x-pdf"):
        raise ApiError(
            415, "UNSUPPORTED_MEDIA_TYPE", "Invalid content type; expected application/pdf."
        )

    max_bytes = int(current_app.config.get("MAX_UPLOAD_MB", 10)) * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise ApiError(
            413,
            "FILE_TOO_LARGE",
            f"File exceeds the {current_app.config.get('MAX_UPLOAD_MB', 10)} MB limit.",
        )

    doc_id = str(uuid.uuid4())
    safe_name = sanitize_filename(raw_filename)
    title = custom_title.strip() or safe_name.rsplit(".", 1)[0]
    storage_path = f"{uid}/{doc_id}/{safe_name}"
    now = _utc_now_iso()

    upload_pdf_to_storage(storage_path, file_bytes)

    supabase = get_supabase_admin()
    doc_row = {
        "id": doc_id,
        "user_id": uid,
        "title": title,
        "filename": safe_name,
        "storage_path": storage_path,
        "mime_type": "application/pdf",
        "size_bytes": len(file_bytes),
        "page_count": 0,
        "status": "processing",
        "error_message": None,
        "created_at": now,
        "updated_at": now,
    }
    supabase.table("documents").insert(doc_row).execute()

    return _process_and_store_chunks(uid, doc_id, title, file_bytes)


def retry_document(uid: str, doc_id: str) -> dict[str, Any]:
    """Re-download a failed document from Storage and re-run extraction."""
    doc = _get_owned_document(uid, doc_id)
    file_bytes = download_pdf_from_storage(doc["storage_path"])
    return _process_and_store_chunks(uid, doc_id, doc["title"], file_bytes)


def get_document_view_url(uid: str, doc_id: str) -> str:
    """Return a short-lived signed URL for viewing the PDF."""
    doc = _get_owned_document(uid, doc_id)
    url = create_signed_view_url(doc["storage_path"], expires_in=300)
    if not url:
        raise ApiError(502, "STORAGE_ERROR", "Could not generate a preview link for this PDF.")
    return url


def delete_document(uid: str, doc_id: str) -> None:
    """Delete a document from Storage and Postgres (chunks cascade)."""
    doc = _get_owned_document(uid, doc_id)
    try:
        delete_pdf_from_storage(doc["storage_path"])
    except Exception:
        pass  # Still remove metadata if storage object was already absent

    supabase = get_supabase_admin()
    supabase.table("documents").delete().eq("id", doc_id).eq("user_id", uid).execute()
