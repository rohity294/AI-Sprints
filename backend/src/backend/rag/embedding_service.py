

from pathlib import Path
from typing import Any
import json
import logging
import time

from backend.rag.chroma_repository import ChromaRepository
from backend.rag.gemini_client import GeminiClient


DATA_DIRECTORY = Path(__file__).resolve().parents[3] / "data"


logger = logging.getLogger("backend.rag.embedding_service")

class EmbeddingService:
    def __init__(self, chunk_method: str="fixed"):
        self.chunked_data = self.read_chunked_data(file_name=f"{chunk_method}_chunked_data.json")
        self.embedding_client = GeminiClient()
        self.chroma_repository = ChromaRepository(chunk_method=chunk_method)

    def read_chunked_data(self, file_name: str = "fixed_chunked_data.json") -> list[dict[str, Any]]:
        file_path = DATA_DIRECTORY / file_name
        started_at = time.perf_counter()
        logger.info("chunked_data_read_started path=%s", file_path)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                sources = json.load(f)
            chunks = [
                chunk
                for source in sources
                for chunk in source["chunks"]
            ]
        except Exception as error:
            logger.error(
                "chunked_data_read_failed path=%s error_type=%s",
                file_path,
                type(error).__name__,
            )
            raise

        logger.info(
            "chunked_data_read_finished path=%s sources=%d records=%d duration_ms=%.2f",
            file_path,
            len(sources),
            len(chunks),
            (time.perf_counter() - started_at) * 1000,
        )
        return chunks

    def create_embeddings(self) -> None:
        started_at = time.perf_counter()
        total_records = len(self.chunked_data)
        processed_records = 0
        total_content_chars = 0
        logger.info(
            "embedding_started collection=%s model=%s records=%d",
            self.chroma_repository.collection_name,
            self.embedding_client.embedding_model,
            total_records,
        )

        for record_number, chunk in enumerate(self.chunked_data, start=1):
            content = chunk["content"]
            metadata = {
                key: value
                for key, value in chunk["metadata"].items()
                if value is not None
            }
            chunk_id = metadata["chunk_id"]
            content_chars = len(content)
            total_content_chars += content_chars
            record_started_at = time.perf_counter()
            logger.info(
                "embedding_record_started chunk_id=%s progress=%d/%d batch_records=1 content_chars=%d",
                chunk_id,
                record_number,
                total_records,
                content_chars,
            )

            embedding_started_at = time.perf_counter()
            # Wait 1 second wait after each embedding request to avoid hitting rate limits
            try:
                embedding = self.embedding_client.embed_content(
                    contents=content,
                )
                time.sleep(1)
            except Exception as error:
                logger.error(
                    "embedding_record_failed chunk_id=%s stage=embedding batch_records=1 duration_ms=%.2f error_type=%s",
                    chunk_id,
                    (time.perf_counter() - embedding_started_at) * 1000,
                    type(error).__name__,
                )
                raise

            if not embedding.embeddings or embedding.embeddings[0].values is None:
                logger.error(
                    "embedding_record_failed chunk_id=%s stage=embedding batch_records=1 duration_ms=%.2f error_type=RuntimeError",
                    chunk_id,
                    (time.perf_counter() - embedding_started_at) * 1000,
                )
                raise RuntimeError("Embedding failed for chunk_id=%s" % chunk_id)

            vector = embedding.embeddings[0].values
            upsert_started_at = time.perf_counter()
            try:
                self.chroma_repository.upsert(
                    chunk_id=chunk_id,
                    content=content,
                    metadata=metadata,
                    embedding=vector,
                )
            except Exception as error:
                logger.error(
                    "embedding_record_failed chunk_id=%s stage=upsert batch_records=1 duration_ms=%.2f error_type=%s",
                    chunk_id,
                    (time.perf_counter() - upsert_started_at) * 1000,
                    type(error).__name__,
                )
                raise

            processed_records += 1
            logger.info(
                "embedding_record_finished chunk_id=%s progress=%d/%d batch_records=1 content_chars=%d vector_dimensions=%d embedding_duration_ms=%.2f upsert_duration_ms=%.2f duration_ms=%.2f",
                chunk_id,
                record_number,
                total_records,
                content_chars,
                len(vector),
                (upsert_started_at - embedding_started_at) * 1000,
                (time.perf_counter() - upsert_started_at) * 1000,
                (time.perf_counter() - record_started_at) * 1000,
            )

        logger.info(
            "embedding_finished collection=%s model=%s processed_records=%d records=%d content_chars=%d duration_ms=%.2f",
            self.chroma_repository.collection_name,
            self.embedding_client.embedding_model,
            processed_records,
            total_records,
            total_content_chars,
            (time.perf_counter() - started_at) * 1000,
        )