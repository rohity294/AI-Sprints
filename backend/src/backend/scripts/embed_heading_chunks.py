from dotenv import load_dotenv

from backend.logging_config import configure_logging
from backend.rag.embedding_service import EmbeddingService


def run() -> None:
    embedding_service = EmbeddingService(chunk_method="heading")
    embedding_service.create_embeddings()


def main() -> None:
    configure_logging()
    load_dotenv()
    run()


if __name__ == "__main__":
    main()
