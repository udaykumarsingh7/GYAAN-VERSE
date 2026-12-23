import os


class Config:
    """Application configuration loaded from environment variables."""

    FLASK_ENV: str = os.getenv("FLASK_ENV", "development")
    DEBUG: bool = FLASK_ENV == "development"
    TESTING: bool = False
    PORT: int = int(os.getenv("PORT", "5000"))

    FRONTEND_ORIGIN: str = os.getenv(
        "FRONTEND_ORIGIN",
        "http://localhost:5173,https://gyaan-verse-1.onrender.com",
    )

    # Upload limits (used from Module 3)
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    MAX_CONTENT_LENGTH: int = MAX_UPLOAD_MB * 1024 * 1024
    MAX_PDF_PAGES: int = int(os.getenv("MAX_PDF_PAGES", "200"))

    # Supabase credentials (service role key is backend-only)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY") or os.getenv(
        "VITE_SUPABASE_ANON_KEY", ""
    )
    SUPABASE_SERVICE_ROLE_KEY: str = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_SERVICE_KEY")
        or os.getenv("SUPABASE_KEY", "")
    )

    # Groq & RAG (backend only — used from Modules 4 & 5)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    RAG_MODE: str = os.getenv("RAG_MODE", "hybrid")

    # Rate limiting defaults (NFR-08)
    AI_RATE_LIMIT_PER_MIN: int = int(os.getenv("AI_RATE_LIMIT_PER_MIN", "20"))
    AI_RATE_LIMIT_PER_DAY: int = int(os.getenv("AI_RATE_LIMIT_PER_DAY", "200"))
