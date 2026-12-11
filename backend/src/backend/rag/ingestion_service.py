import json
import logging
from datetime import datetime
from csv import DictReader
from pathlib import Path
from pydantic import ValidationError
from backend.rag.metadata_models import DocumentMetadata, DocumentModel, DocumentStatus
import hashlib

logger = logging.getLogger("backend.rag.ingestion_service")

KNOWLEDGE_BASE_MANIFEST = "knowledge_base_manifest.csv"
DATA_DIRECTORY = Path(__file__).resolve().parents[3] / "data"

class IngestionService:
    def __init__(self):
        self.valid_document_metadata = []
        self.rejected_document_metadata = []

    def ingest(self):
        # read metadata csv and add to ingested_documents
        manifest_path = DATA_DIRECTORY / KNOWLEDGE_BASE_MANIFEST
        seen_source_ids = set()
        logger.info("ingestion_started manifest=%s", manifest_path)
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                reader = DictReader(f)
                for row in reader:
                    source_id = row["source_id"]
                    # Check for duplicate source IDs before processing further.
                    if source_id in seen_source_ids:
                        self.rejected_document_metadata.append(row)
                        logger.warning(
                            "duplicate_source_id_rejected source_id=%s",
                            source_id,
                        )
                        continue
                    # Record IDs before validation so invalid rows still count as seen.
                    seen_source_ids.add(source_id)

                    document_metadata = {
                        "source_id": source_id,
                        "title": row["title"],
                        "document_type": row["document_type"],
                        "version": row["version"],
                        "effective_date": datetime.fromisoformat(row["effective_date"]),
                        "access_label": row["access_label"],
                        "status": row["status"],
                        "relative_path": row["relative_path"],
                        "checksum": None,
                        "ingested_at": datetime.now()
                    }
                    try:
                        document_metadata = DocumentMetadata(**document_metadata)
                    except ValidationError as error:
                        self.rejected_document_metadata.append(document_metadata)
                        logger.warning(
                            "metadata_validation_failed source_id=%s error_type=%s",
                            source_id,
                            type(error).__name__,
                        )
                        continue

                    self._verify_documents(document_metadata)

        except OSError as error:
            logger.error(
                "manifest_read_failed path=%s error_type=%s",
                manifest_path,
                type(error).__name__,
            )
            raise
        except Exception as error:
            logger.error(
                "manifest_processing_failed path=%s error_type=%s",
                manifest_path,
                type(error).__name__,
            )
            raise
        
        self._calculate_document_checksum()
        logger.info(
            "ingestion_finished accepted=%d rejected=%d",
            len(self.valid_document_metadata),
            len(self.rejected_document_metadata),
        )

    def _verify_documents(self, document_metadata: DocumentMetadata) -> None:
        source_id = document_metadata.source_id
        # Check if the document is superseded and reject it if so.
        if document_metadata.status is DocumentStatus.SUPERSEDED:
            self.rejected_document_metadata.append(document_metadata)
            logger.warning(
                "superseded_document_rejected source_id=%s",
                source_id,
            )
            return

        # Check if the document exists and can be opened.
        try:
            doc_path = DATA_DIRECTORY / document_metadata.relative_path
            if not doc_path.exists():
                raise FileNotFoundError(f"Document not found: {doc_path}")
        except FileNotFoundError as error:
            logger.error(
                "document_rejected source_id=%s error_type=%s",
                source_id,
                type(error).__name__,
            )
            self.rejected_document_metadata.append(document_metadata)
            return

        self.valid_document_metadata.append(DocumentModel(
            metadata=document_metadata,
            document_exists=True,
        ))


    def _calculate_document_checksum(self):
        for doc in self.valid_document_metadata:
            with open(DATA_DIRECTORY / doc.metadata.relative_path, "rb") as f:
                checksum = hashlib.file_digest(f, "sha256").hexdigest()
            doc.metadata.checksum = checksum
        return None


    def write_normalized_documents_to_json(self):
        dict_documents = []
        for doc in self.valid_document_metadata:
            doc_item = {
                "metadata": doc.metadata.dict(),
                "document_exists": doc.document_exists
            }
            dict_documents.append(doc_item)

        with open(DATA_DIRECTORY / "normalized_documents.json", "w", encoding="utf-8") as f:
            json.dump(dict_documents, f, ensure_ascii=False, indent=4, default=str) 