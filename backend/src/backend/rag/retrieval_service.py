
import logging
import time
from collections.abc import Sequence
from dataclasses import dataclass

from chromadb.api.types import Where

from backend.rag.chroma_repository import ChromaRepository
from backend.rag.gemini_client import GeminiClient
from backend.rag.metadata_models import AccessLabel, DocumentType


logger = logging.getLogger("backend.rag.retrieval_service")
MAX_GENERATION_ATTEMPTS = 3
GENERATION_RETRY_BASE_DELAY_SECONDS = 2
RETRYABLE_GENERATION_ERRORS = ("503", "unavailable", "high demand")


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    content: str
    distance: float
    access_label: AccessLabel
    version: str
    document_type: DocumentType


@dataclass(frozen=True)
class PromptResult:
    answer: str
    chunk_ids: list[str]
    chunks: list[RetrievedChunk]
    distance_scores: list[float]
    rerank_scores: list[float]
    rerank: bool


class RetrievalService:
    def __init__(self, chunk_method: str = "fixed"):
        self.chroma_repository = ChromaRepository(chunk_method=chunk_method)
        self.gemini_client = GeminiClient()

    def submit_prompt(
        self,
        question: str,
        *,
        rerank: bool,
        top_k: int = 5,
        access_label: AccessLabel | None = None,
        version: str | None = None,
        document_type: DocumentType | None = None,
    ) -> PromptResult:
        chunks, rerank_scores, rerank_applied = self._retrieve(
            query=question,
            top_k=top_k,
            rerank=rerank,
            access_label=access_label,
            version=version,
            document_type=document_type,
        )
        answer = self.generate_response(
            question,
            [chunk.content for chunk in chunks],
        )
        return PromptResult(
            answer=answer,
            chunk_ids=[chunk.chunk_id for chunk in chunks],
            chunks=chunks,
            distance_scores=(
                []
                if rerank_applied
                else [chunk.distance for chunk in chunks]
            ),
            rerank_scores=rerank_scores,
            rerank=rerank_applied,
        )

    def _retrieve(
        self,
        *,
        query: str,
        top_k: int,
        rerank: bool,
        access_label: AccessLabel | None,
        version: str | None,
        document_type: DocumentType | None,
    ) -> tuple[list[RetrievedChunk], list[float], bool]:
        started_at = time.perf_counter()
        logger.info(
            "retrieval_started collection=%s model=%s query_chars=%d top_k=%d",
            self.chroma_repository.collection_name,
            self.gemini_client.embedding_model,
            len(query),
            top_k,
        )

        embedding_started_at = time.perf_counter()
        query_embedding = self._embed_query(query, embedding_started_at)
        query_started_at = time.perf_counter()
        where = self._build_where_clause(
            access_label=access_label,
            version=version,
            document_type=document_type,
        )
        retrieved_chunks = self._search_documents(
            query_embedding,
            top_k,
            where=where or None,
        )

        rerank_applied = rerank and bool(retrieved_chunks)
        rerank_scores: list[float] = []
        if rerank_applied:
            ranked_chunks = self._rerank_chunks(query, retrieved_chunks)
            retrieved_chunks = [chunk for chunk, _ in ranked_chunks]
            rerank_scores = [score for _, score in ranked_chunks]

        logger.info(
            "retrieval_finished collection=%s results=%d embedding_duration_ms=%.2f query_duration_ms=%.2f duration_ms=%.2f",
            self.chroma_repository.collection_name,
            len(retrieved_chunks),
            (query_started_at - embedding_started_at) * 1000,
            (time.perf_counter() - query_started_at) * 1000,
            (time.perf_counter() - started_at) * 1000,
        )
        return retrieved_chunks, rerank_scores, rerank_applied

    def _build_where_clause(
        self,
        *,
        access_label: AccessLabel | None,
        version: str | None,
        document_type: DocumentType | None,
    ) -> Where:
        filters: list[Where] = []
        if access_label is not None:
            filters.append({"access_label": access_label.value})
        if version is not None:
            filters.append({"version": version})
        if document_type is not None:
            filters.append({"document_type": document_type.value})

        if not filters:
            return {}
        if len(filters) == 1:
            return filters[0]
        return {"$and": filters}

    def _embed_query(
        self,
        query: str,
        started_at: float,
    ) -> Sequence[float]:
        try:
            response = self.gemini_client.embed_content(contents=query)
        except Exception as error:
            logger.error(
                "retrieval_failed stage=embedding duration_ms=%.2f error_type=%s",
                (time.perf_counter() - started_at) * 1000,
                type(error).__name__,
            )
            raise

        if not response.embeddings or response.embeddings[0].values is None:
            logger.error(
                "retrieval_failed stage=embedding duration_ms=%.2f error_type=RuntimeError",
                (time.perf_counter() - started_at) * 1000,
            )
            raise RuntimeError("Embedding failed for the retrieval query")

        return response.embeddings[0].values

    def _search_documents(
        self,
        query_embedding: Sequence[float],
        n_results: int,
        *,
        where: Where | None = None,
    ) -> list[RetrievedChunk]:
        started_at = time.perf_counter()
        try:
            results = self.chroma_repository.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
            )
        except Exception as error:
            logger.error(
                "retrieval_failed stage=query duration_ms=%.2f error_type=%s",
                (time.perf_counter() - started_at) * 1000,
                type(error).__name__,
            )
            raise

        ids_by_query = results.get("ids")
        documents = results.get("documents")
        distances = results.get("distances")
        metadatas = results.get("metadatas")
        if (
            ids_by_query is None
            or documents is None
            or distances is None
            or metadatas is None
        ):
            logger.error(
                "retrieval_failed stage=query_response error_type=RuntimeError",
            )
            raise RuntimeError(
                "Chroma query response did not contain ids, documents, distances, or metadatas"
            )

        if not ids_by_query or not documents or not distances or not metadatas:
            logger.error(
                "retrieval_failed stage=query_response error_type=RuntimeError",
            )
            raise RuntimeError("Chroma query response did not contain query results")

        chunk_ids = ids_by_query[0]
        chunk_documents = documents[0]
        chunk_distances = distances[0]
        chunk_metadatas = metadatas[0]
        if chunk_metadatas is None:
            logger.error(
                "retrieval_failed stage=query_response error_type=RuntimeError",
            )
            raise RuntimeError("Chroma query did not return chunk metadata")
        if (
            not chunk_ids
            and not chunk_documents
            and not chunk_distances
            and not chunk_metadatas
        ):
            return []

        if not (
            len(chunk_ids)
            == len(chunk_documents)
            == len(chunk_distances)
            == len(chunk_metadatas)
        ):
            logger.error(
                "retrieval_failed stage=query_response error_type=RuntimeError",
            )
            raise RuntimeError("Chroma query result fields had different lengths")

        retrieved_chunks = []
        for chunk_id, document, distance, metadata in zip(
            chunk_ids,
            chunk_documents,
            chunk_distances,
            chunk_metadatas,
        ):
            if document is None:
                logger.error(
                    "retrieval_failed stage=query_response error_type=RuntimeError",
                )
                raise RuntimeError("Chroma query returned an empty document")
            if metadata is None:
                logger.error(
                    "retrieval_failed stage=query_response error_type=RuntimeError",
                )
                raise RuntimeError("Chroma query returned empty chunk metadata")
            try:
                access_label = AccessLabel(metadata["access_label"])
                version = metadata["version"]
                document_type = DocumentType(metadata["document_type"])
            except (KeyError, TypeError, ValueError) as error:
                logger.error(
                    "retrieval_failed stage=query_response error_type=%s",
                    type(error).__name__,
                )
                raise RuntimeError(
                    "Chroma query returned invalid chunk metadata"
                ) from error
            if not isinstance(version, str):
                logger.error(
                    "retrieval_failed stage=query_response error_type=RuntimeError",
                )
                raise RuntimeError("Chroma query returned an invalid chunk version")
            retrieved_chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    content=document,
                    distance=distance,
                    access_label=access_label,
                    version=version,
                    document_type=document_type,
                )
            )

        return retrieved_chunks

    def _rerank_chunks(
        self,
        question: str,
        relevant_chunks: list[RetrievedChunk],
    ) -> list[tuple[RetrievedChunk, float]]:
        query_words = set(question.lower().split())
        return sorted(
            (
                (
                    chunk,
                    float(
                        len(
                            query_words
                            & set(chunk.content.lower().split())
                        )
                    ),
                )
                for chunk in relevant_chunks
            ),
            key=lambda item: item[1],
            reverse=True,
        )

    def generate_response(
        self,
        question: str,
        relevant_chunks: list[str],
    ) -> str:
        context = "\n\n".join(relevant_chunks)
        prompt = self._build_prompt(question, context)

        return self._generate_response_with_retries(
            prompt=prompt,
            question_chars=len(question),
            context_chunks=len(relevant_chunks),
            context_chars=len(context),
        )


    @staticmethod
    def _build_prompt(question: str, context: str) -> str:
        return (
            f"""
            You are a helpful assistant.
            Use the supplied context to answer the question.
            If the answer is not found in the context, say you don't know.
            Keep the answer concise.
            Do not format the answer in any special way.

            Context:\n{context}\n\n

            Question:\n{question}
            """
        )

    def _generate_response_with_retries(
        self,
        *,
        prompt: str,
        question_chars: int,
        context_chunks: int,
        context_chars: int,
    ) -> str:
        started_at = time.perf_counter()
        logger.info(
            "response_generation_started model=%s question_chars=%d context_chunks=%d context_chars=%d",
            self.gemini_client.generation_model,
            question_chars,
            context_chunks,
            context_chars,
        )

        for attempt in range(1, MAX_GENERATION_ATTEMPTS + 1):
            attempt_started_at = time.perf_counter()
            try:
                response = self.gemini_client.generate_content(contents=prompt)
            except Exception as error:
                if (
                    self._is_retryable_generation_error(error)
                    and attempt < MAX_GENERATION_ATTEMPTS
                ):
                    wait_seconds = GENERATION_RETRY_BASE_DELAY_SECONDS * 2 ** (
                        attempt - 1
                    )
                    logger.warning(
                        "response_generation_retry attempt=%d/%d wait_seconds=%d error_type=%s",
                        attempt,
                        MAX_GENERATION_ATTEMPTS,
                        wait_seconds,
                        type(error).__name__,
                    )
                    time.sleep(wait_seconds)
                    continue

                logger.error(
                    "response_generation_failed attempt=%d/%d duration_ms=%.2f error_type=%s",
                    attempt,
                    MAX_GENERATION_ATTEMPTS,
                    (time.perf_counter() - attempt_started_at) * 1000,
                    type(error).__name__,
                )
                raise

            answer = response.text
            if not answer:
                logger.error(
                    "response_generation_failed stage=response_validation attempt=%d/%d error_type=RuntimeError",
                    attempt,
                    MAX_GENERATION_ATTEMPTS,
                )
                raise RuntimeError("Gemini returned an empty response")

            logger.info(
                "response_generation_finished attempt=%d/%d answer_chars=%d duration_ms=%.2f",
                attempt,
                MAX_GENERATION_ATTEMPTS,
                len(answer),
                (time.perf_counter() - started_at) * 1000,
            )
            return answer

        logger.error(
            "response_generation_failed stage=attempts_exhausted attempts=%d error_type=RuntimeError",
            MAX_GENERATION_ATTEMPTS,
        )
        raise RuntimeError("Response generation attempts were exhausted")

    @staticmethod
    def _is_retryable_generation_error(error: Exception) -> bool:
        error_text = str(error).lower()
        return any(
            marker in error_text
            for marker in RETRYABLE_GENERATION_ERRORS
        )
   