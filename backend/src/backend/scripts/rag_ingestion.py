from backend.logging_config import configure_logging
from dotenv import load_dotenv
from backend.scripts.chunk_documents import run as run_chunking
from backend.scripts.embed_fixed_chunks import run as run_fixed_embeddings
from backend.scripts.embed_heading_chunks import run as run_heading_embeddings
from backend.scripts.ingest_documents import run as run_ingestion


def run_pipeline() -> None:
    run_ingestion()
    run_chunking()
    run_fixed_embeddings()
    run_heading_embeddings()


def main() -> None:
    configure_logging()
    load_dotenv()
    run_pipeline()

if __name__ == "__main__":
    main()