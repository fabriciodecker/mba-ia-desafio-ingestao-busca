from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import get_settings
from token_usage import estimate_tokens


def get_embeddings(settings):
    if settings.provider == "gemini":
        return GoogleGenerativeAIEmbeddings(
            model=settings.google_embedding_model,
            google_api_key=settings.google_api_key,
        )

    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
    )


def load_pdf(pdf_path: str):
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}. Configure PDF_PATH in the .env file."
        )

    return PyPDFLoader(str(path)).load()


def split_documents(documents, chunk_size: int = 1000, chunk_overlap: int = 150):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return splitter.split_documents(documents)


def ingest_pdf(pdf_path: str | None = None, provider: str | None = None):
    settings = get_settings(provider)
    selected_pdf = pdf_path or settings.pdf_path
    documents = load_pdf(selected_pdf)
    chunks = split_documents(
        documents,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    embedding_model = (
        settings.google_embedding_model
        if settings.provider == "gemini"
        else settings.openai_embedding_model
    )
    estimated_tokens = sum(
        estimate_tokens(chunk.page_content, embedding_model) for chunk in chunks
    )

    embeddings = get_embeddings(settings)
    print(
        f"Preparando embeddings de {len(chunks)} chunk(s); "
        f"estimativa de entrada: ~{estimated_tokens} tokens (tiktoken)."
    )
    PGVector.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=settings.collection_name,
        connection=settings.database_url,
        pre_delete_collection=settings.pre_delete_collection,
        use_jsonb=True,
    )

    print(
        f"Ingestão concluída: {len(documents)} página(s), "
        f"{len(chunks)} chunk(s), coleção '{settings.collection_name}'."
    )
    print(
        f"TOKENS DE EMBEDDING (estimativa tiktoken): "
        f"~{estimated_tokens} no total."
    )


if __name__ == "__main__":
    try:
        ingest_pdf()
    except Exception as exc:
        print(f"Erro durante a ingestão: {exc}")