from uuid import uuid4

from fastapi import APIRouter, Request

from backend.rag.retrieval_service import RetrievalService
from backend.schemas.rag_schemas import PromptChunkResponse, PromptRequest, PolicyMetadataResponse


rag_router = APIRouter()


@rag_router.post("/complaints/prompt", response_model=PolicyMetadataResponse)
def submit_prompt(
    req: PromptRequest,
    request: Request,
) -> PolicyMetadataResponse:
    retrieval_service: RetrievalService = request.app.state.retrieval_service
    result = retrieval_service.submit_prompt(
        req.question,
        rerank=req.rerank,
        access_label=req.access_label,
        version=req.version,
        document_type=req.document_type,
    )
    return PolicyMetadataResponse(
        user_id=req.user_id,
        message_id=str(uuid4()),
        answer=result.answer,
        chunk_ids=result.chunk_ids,
        chunks=[
            PromptChunkResponse(
                chunk_id=chunk.chunk_id,
                access_label=chunk.access_label,
                version=chunk.version,
                document_type=chunk.document_type,
            )
            for chunk in result.chunks
        ],
        answer_distance_score=result.distance_scores,
        rerank=result.rerank,
        answer_rerank_score=result.rerank_scores,
    )