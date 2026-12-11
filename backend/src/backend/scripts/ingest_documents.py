from backend.logging_config import configure_logging
from backend.rag.ingestion_service import IngestionService


def run() -> None:
    ingestion_service = IngestionService()
    ingestion_service.ingest()
    ingestion_service.write_normalized_documents_to_json()


def main() -> None:
    configure_logging()
    run()


if __name__ == "__main__":
    main()
