from collections.abc import Sequence
from pathlib import Path
from typing import Any

from backend.exceptions.custom_exceptions import DataNotFoundException
import chromadb
from chromadb.api.types import QueryResult, Where


DATA_DIRECTORY = Path(__file__).resolve().parents[3] / "data"
CHROMADB_DATA = "chromadb_data"
COLLECTION_NAME = "policy_embeddings"


class ChromaRepository:
    def __init__(self, chunk_method: str = "fixed"):
        self._client = chromadb.PersistentClient(
            path=DATA_DIRECTORY / CHROMADB_DATA
        )
        self._collection = self._client.get_or_create_collection(
            name=f"{chunk_method}_{COLLECTION_NAME}",
            embedding_function=None,
            configuration={"hnsw": {"space": "l2"}},
        )

    @property
    def collection_name(self) -> str:
        return self._collection.name

    def upsert(
        self,
        *,
        chunk_id: str,
        content: str,
        metadata: dict[str, Any],
        embedding: list[float],
    ) -> None:
        self._collection.upsert(
            documents=[content],
            metadatas=[metadata],
            ids=[chunk_id],
            embeddings=[embedding],
        )

    def query(
        self,
        *,
        query_embeddings: list[Sequence[float]],
        n_results: int,
        where: Where | None = None,
    ) -> QueryResult:

        result =  self._collection.query(
            query_embeddings=query_embeddings,
            n_results=n_results,
            where=where,
            include=["metadatas", "documents", "distances"],
        )

        if not result["ids"]:
            raise DataNotFoundException("Chroma query returned no results")

        return result