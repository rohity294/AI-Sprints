from pydantic import BaseModel
from enum import Enum
from datetime import datetime
from langchain_core.documents import Document


class AccessLabel(str, Enum):
    INTERNAL = "Internal"
    RESTRICTED = "Restricted"

class DocumentStatus(str, Enum):
    APPROVED = "Approved"
    SUPERSEDED = "Superseded"

class DocumentType(str, Enum):
    POLICY = "Policy"
    PLAYBOOK = "Playbook"
    GUIDE = "Guide"
    BULLETIN = "Bulletin"
    FAQ = "FAQ"
    CASEBOOK = "Casebook"

class DocumentMetadata(BaseModel):
    source_id: str
    title: str
    document_type: DocumentType
    version: str
    effective_date: datetime
    access_label: AccessLabel
    status: DocumentStatus
    relative_path: str
    checksum: str | None = None
    ingested_at: datetime

class DocumentModel(BaseModel):
    metadata: DocumentMetadata
    document_exists: bool | None = None
    heading_chunks: list[Document] | list[dict] | None = None
    fixed_chunks: list[Document] | None = None


class ChunkMetadata(BaseModel):
    chunk_id: str
    source_id: str
    section_title: str | None = None
    document_type: DocumentType
    version: str
    effective_date: datetime
    chunk_sequence: int | None = None
    chunk_size: int
    access_label: AccessLabel