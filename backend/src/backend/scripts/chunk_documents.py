from backend.logging_config import configure_logging
from backend.rag.chunk_service import ChunkingService


def run() -> None:
    chunking_service = ChunkingService()
    chunking_service.add_chunks_to_metadata()
    chunking_service.write_heading_chunks_to_json()
    chunking_service.write_fixed_chunks_to_json()


def main() -> None:
    configure_logging()
    run()


if __name__ == "__main__":
    main()
