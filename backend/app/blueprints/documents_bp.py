from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.services.document_service import (
    delete_document,
    get_document,
    get_document_view_url,
    list_documents,
    retry_document,
    upload_document,
)

documents_bp = Blueprint("documents", __name__)


@documents_bp.get("/documents")
@require_auth
def list_user_documents():
    """List all documents belonging to the authenticated student (FR-03)."""
    docs = list_documents(g.uid)
    return jsonify({"documents": docs})


@documents_bp.post("/documents")
@require_auth
def upload_user_document():
    """Upload a PDF, store it, and extract text chunks (FR-03)."""
    if "file" not in request.files:
        raise ApiError(400, "MISSING_FILE", "Please attach a PDF file under the 'file' field.")

    uploaded = request.files["file"]
    filename = uploaded.filename or ""
    if not filename:
        raise ApiError(400, "MISSING_FILENAME", "Uploaded file must have a filename.")

    file_bytes = uploaded.read()
    title = request.form.get("title", "")
    doc = upload_document(
        uid=g.uid,
        raw_filename=filename,
        content_type=uploaded.mimetype or "",
        file_bytes=file_bytes,
        custom_title=title,
    )
    return jsonify({"document": doc}), 201


@documents_bp.get("/documents/<doc_id>")
@require_auth
def get_user_document(doc_id: str):
    doc = get_document(g.uid, doc_id)
    return jsonify({"document": doc})


@documents_bp.get("/documents/<doc_id>/view-url")
@require_auth
def view_user_document(doc_id: str):
    url = get_document_view_url(g.uid, doc_id)
    return jsonify({"url": url})


@documents_bp.post("/documents/<doc_id>/retry")
@require_auth
def retry_user_document(doc_id: str):
    doc = retry_document(g.uid, doc_id)
    return jsonify({"document": doc})


@documents_bp.delete("/documents/<doc_id>")
@require_auth
def delete_user_document(doc_id: str):
    delete_document(g.uid, doc_id)
    return jsonify({"deleted": True, "id": doc_id})
