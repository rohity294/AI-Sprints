from pydantic import BaseModel
from backend.rag.metadata_models import AccessLabel, DocumentType

class PromptRequest(BaseModel):
    user_id: str
    question: str
    rerank: bool = False
    access_label: AccessLabel | None = None
    version: str | None = None
    document_type: DocumentType | None = None


class PromptChunkResponse(BaseModel):
    chunk_id: str
    access_label: AccessLabel
    version: str
    document_type: DocumentType

class PolicyMetadataResponse(BaseModel):
    user_id: str
    message_id: str
    answer: str
    chunk_ids: list[str]
    chunks: list[PromptChunkResponse]
    answer_distance_score: list[float]
    rerank: bool
    answer_rerank_score: list[float]

