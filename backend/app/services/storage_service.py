from app.extensions import get_supabase_admin

DOCUMENTS_BUCKET = "documents"


def upload_pdf_to_storage(storage_path: str, file_bytes: bytes) -> None:
    """Upload PDF bytes to private Supabase Storage bucket."""
    supabase = get_supabase_admin()
    supabase.storage.from_(DOCUMENTS_BUCKET).upload(
        path=storage_path,
        file=file_bytes,
        file_options={"content-type": "application/pdf", "upsert": "true"},
    )


def download_pdf_from_storage(storage_path: str) -> bytes:
    """Download PDF bytes from Supabase Storage."""
    supabase = get_supabase_admin()
    return supabase.storage.from_(DOCUMENTS_BUCKET).download(storage_path)


def create_signed_view_url(storage_path: str, expires_in: int = 300) -> str:
    """Generate a short-lived signed URL for viewing a private PDF."""
    supabase = get_supabase_admin()
    res = supabase.storage.from_(DOCUMENTS_BUCKET).create_signed_url(storage_path, expires_in)
    if isinstance(res, dict):
        return res.get("signedURL") or res.get("signedUrl") or ""
    return getattr(res, "signed_url", "") or ""


def delete_pdf_from_storage(storage_path: str) -> None:
    """Remove PDF file from Supabase Storage."""
    supabase = get_supabase_admin()
    supabase.storage.from_(DOCUMENTS_BUCKET).remove([storage_path])
