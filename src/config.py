import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    provider: str
    openai_api_key: str | None
    openai_embedding_model: str | None
    openai_chat_model: str | None
    google_api_key: str | None
    google_embedding_model: str | None
    google_chat_model: str | None
    database_url: str
    collection_name: str
    pdf_path: str
    pre_delete_collection: bool
    chunk_size: int
    chunk_overlap: int
    search_k: int


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(name: str, value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc


def get_settings(provider: str | None = None) -> Settings:
    openai_key = os.getenv("OPENAI_API_KEY")
    google_key = os.getenv("GOOGLE_API_KEY")
    provider = (provider or os.getenv("AI_PROVIDER", "")).strip().lower()

    if provider not in {"openai", "gemini"}:
        if provider:
            raise RuntimeError("AI_PROVIDER must be 'openai' or 'gemini'.")
        provider = "openai" if openai_key else "gemini"

    if provider == "openai" and not openai_key:
        raise RuntimeError("OPENAI_API_KEY is not configured.")
    if provider == "gemini" and not google_key:
        raise RuntimeError("GOOGLE_API_KEY is not configured.")

    openai_embedding_model = os.getenv("OPENAI_EMBEDDING_MODEL")
    openai_chat_model = os.getenv("OPENAI_CHAT_MODEL")
    google_embedding_model = os.getenv("GOOGLE_EMBEDDING_MODEL")
    google_chat_model = os.getenv("GOOGLE_CHAT_MODEL")

    if provider == "openai":
        if not openai_embedding_model:
            raise RuntimeError(
                "OPENAI_EMBEDDING_MODEL is not configured in the environment."
            )
        if not openai_chat_model:
            raise RuntimeError(
                "OPENAI_CHAT_MODEL is not configured in the environment."
            )

    if provider == "gemini":
        if not google_embedding_model:
            raise RuntimeError(
                "GOOGLE_EMBEDDING_MODEL is not configured in the environment."
            )
        if not google_chat_model:
            raise RuntimeError(
                "GOOGLE_CHAT_MODEL is not configured in the environment."
            )

    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/rag",
    )
    collection_name = os.getenv("PG_VECTOR_COLLECTION_NAME", "pdf_documents")
    pdf_path = os.getenv("PDF_PATH", "input/document.pdf")
    chunk_size = _as_int("CHUNK_SIZE", os.getenv("CHUNK_SIZE"), 1000)
    chunk_overlap = _as_int("CHUNK_OVERLAP", os.getenv("CHUNK_OVERLAP"), 150)
    search_k = _as_int("SEARCH_K", os.getenv("SEARCH_K"), 10)

    if not database_url or not collection_name:
        raise RuntimeError(
            "DATABASE_URL and PG_VECTOR_COLLECTION_NAME must be configured."
        )
    if chunk_size <= 0:
        raise RuntimeError("CHUNK_SIZE must be greater than zero.")
    if chunk_overlap < 0:
        raise RuntimeError("CHUNK_OVERLAP cannot be negative.")
    if chunk_overlap >= chunk_size:
        raise RuntimeError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE.")
    if search_k <= 0:
        raise RuntimeError("SEARCH_K must be greater than zero.")

    return Settings(
        provider=provider,
        openai_api_key=openai_key,
        openai_embedding_model=openai_embedding_model,
        openai_chat_model=openai_chat_model,
        google_api_key=google_key,
        google_embedding_model=google_embedding_model,
        google_chat_model=google_chat_model,
        database_url=database_url,
        collection_name=collection_name,
        pdf_path=pdf_path,
        pre_delete_collection=_as_bool(
            os.getenv("PRE_DELETE_COLLECTION"), default=True
        ),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        search_k=search_k,
    )
