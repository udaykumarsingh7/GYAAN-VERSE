import io
from unittest.mock import patch

from app.services.pdf_service import ExtractedChunk, PdfExtractionError


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_upload_rejects_non_pdf(client):
    data = {"file": (io.BytesIO(b"hello world"), "notes.txt", "text/plain")}
    res = client.post(
        "/api/v1/documents",
        headers=_auth_header("token-alice"),
        data=data,
        content_type="multipart/form-data",
    )
    assert res.status_code == 415
    assert res.get_json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_upload_valid_pdf_creates_ready_doc_and_chunks(client, fake_db):
    fake_chunks = [
        ExtractedChunk(
            chunk_index=0,
            page_number=1,
            content="Operating systems manage hardware.",
            token_count=4,
        )
    ]
    with (
        patch("app.services.document_service.upload_pdf_to_storage") as mock_upload,
        patch(
            "app.services.document_service.extract_and_chunk_pdf",
            return_value=(1, fake_chunks),
        ),
    ):
        data = {"file": (io.BytesIO(b"%PDF-1.4 sample"), "os_notes.pdf", "application/pdf")}
        res = client.post(
            "/api/v1/documents",
            headers=_auth_header("token-alice"),
            data=data,
            content_type="multipart/form-data",
        )

    assert res.status_code == 201
    doc = res.get_json()["document"]
    assert doc["status"] == "ready"
    assert doc["page_count"] == 1
    assert mock_upload.called
    assert len(fake_db._tables.get("document_chunks", [])) == 1


def test_upload_scanned_pdf_marks_failed_with_message(client):
    with (
        patch("app.services.document_service.upload_pdf_to_storage"),
        patch(
            "app.services.document_service.extract_and_chunk_pdf",
            side_effect=PdfExtractionError(
                "No extractable text found. Scanned or image-only PDFs are not supported yet."
            ),
        ),
    ):
        data = {"file": (io.BytesIO(b"%PDF-1.4 scanned"), "scan.pdf", "application/pdf")}
        res = client.post(
            "/api/v1/documents",
            headers=_auth_header("token-alice"),
            data=data,
            content_type="multipart/form-data",
        )

    assert res.status_code == 201
    doc = res.get_json()["document"]
    assert doc["status"] == "failed"
    assert "Scanned" in doc["error_message"]


def test_cross_user_document_access_returns_404(client, fake_db):
    fake_db.table("documents").insert(
        {
            "id": "doc-alice-1",
            "user_id": "user-alice",
            "title": "Alice PDF",
            "filename": "alice.pdf",
            "storage_path": "user-alice/doc-alice-1/alice.pdf",
            "status": "ready",
        }
    ).execute()

    res = client.delete("/api/v1/documents/doc-alice-1", headers=_auth_header("token-bob"))
    assert res.status_code == 404
