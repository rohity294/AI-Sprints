import json
import logging
from backend.rag.metadata_models import DocumentModel, ChunkMetadata
from pathlib import Path
from docx import Document as DocxDocumentFunc
from docx.text.paragraph import Paragraph
from docx.table import Table
from langchain_community.document_loaders import Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

logger = logging.getLogger("backend.rag.chunk_service")

NORMALIZED_DOCUMENTS_DATA = "normalized_documents.json"
DATA_DIRECTORY = Path(__file__).resolve().parents[3] / "data"

class ChunkingService:
    def __init__(self):
        self.data_directory = DATA_DIRECTORY
        self.valid_document_metadata = self._read_normalized_data(self.data_directory / NORMALIZED_DOCUMENTS_DATA)
        pass

    def _read_normalized_data(self, file_path: str | Path) -> list[DocumentModel]:
        logger.info("normalized_documents_read_started path=%s", file_path)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            documents = [DocumentModel(**item) for item in data]
        except Exception as error:
            logger.error(
                "normalized_documents_read_failed path=%s error_type=%s",
                file_path,
                type(error).__name__,
            )
            raise

        logger.info(
            "normalized_documents_read_finished path=%s documents=%d",
            file_path,
            len(documents),
        )
        return documents

    def _is_heading(self, paragraph: Paragraph) -> bool:
        text = paragraph.text.strip()
        if not text:
            return False

        # Check built-in or custom Word style names (e.g., "Heading 1", "Title", "Section Header")
        if not paragraph.style or not paragraph.style.name:
            return False
        style_name = paragraph.style.name.lower()
        if "heading" in style_name or "title" in style_name:
            return True

        # Fallback: Check if the entire paragraph is bold and relatively short (common in manual formatting)
        runs = [r for r in paragraph.runs if r.text.strip()]
        if runs and all(r.bold for r in runs) and len(text) < 100:
            return True

        return False

    def _format_table_content(self, table: Table) -> str:
        rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        return "\n".join(["\t".join(row) for row in rows])

    def _chunk_by_heading(self,file_path: str) -> list[Document]:
        doc = DocxDocumentFunc(file_path)
        grouped_docs = []
        current_heading = "Introduction"
        current_content = []

        # Iterate through body elements (paragraphs and tables) in exact document order
        for block in doc.iter_inner_content():
            if isinstance(block, Paragraph):
                text = block.text.strip()
                if not text:
                    continue

                if self._is_heading(block):
                    # Save previous section
                    if current_content:
                        grouped_docs.append(
                            Document(
                                page_content="\n".join(current_content),
                                metadata={"source": file_path, "heading": current_heading}
                            )
                        )
                        current_content = []
                    current_heading = text
                else:
                    current_content.append(text)

            elif isinstance(block, Table):
                current_content.append(self._format_table_content(block))

        # Save the final section
        if current_content:
            grouped_docs.append(
                Document(
                    page_content="\n".join(current_content),
                    metadata={"source": file_path, "heading": current_heading}
                )
            )

        return grouped_docs

    def _chunk_by_fixed_structure(self, doc_path: str | Path):
        loader = Docx2txtLoader(doc_path)
        docs = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,       # Target characters per chunk
            chunk_overlap=50,     # Overlap to preserve context across boundaries
            add_start_index=True,  # Tracks where each chunk starts in the source
        )

        chunks = splitter.split_documents(docs)
        for idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = idx
        return chunks

    def add_chunks_to_metadata(self):
        logger.info(
            "chunking_started documents=%d",
            len(self.valid_document_metadata),
        )
        heading_chunk_count = 0
        fixed_chunk_count = 0
        
        for doc_item in self.valid_document_metadata:
            source_id = doc_item.metadata.source_id
            doc_path = self.data_directory / doc_item.metadata.relative_path
            try:
                heading_chunks = self._chunk_by_heading(str(doc_path))
                doc_item.heading_chunks = heading_chunks

                document_fixed_chunks = self._chunk_by_fixed_structure(doc_path)
                doc_item.fixed_chunks = document_fixed_chunks
            except Exception as error:
                logger.error(
                    "document_chunking_failed source_id=%s path=%s error_type=%s",
                    source_id,
                    doc_path,
                    type(error).__name__,
                )
                raise

            heading_chunk_count += len(heading_chunks)
            fixed_chunk_count += len(document_fixed_chunks)
            logger.info(
                "document_chunking_finished source_id=%s heading_chunks=%d fixed_chunks=%d",
                source_id,
                len(heading_chunks),
                len(document_fixed_chunks),
            )

        logger.info(
            "chunking_finished documents=%d heading_chunks=%d fixed_chunks=%d",
            len(self.valid_document_metadata),
            heading_chunk_count,
            fixed_chunk_count,
        )


    # split this function into 2 functions: one for heading chunks and one for fixed chunks
    def write_heading_chunks_to_json(self):
        output_path = self.data_directory / "heading_chunked_data.json"
        chunked_data = []
        heading_chunk_count = 0

        logger.info(
            "chunked_data_write_started path=%s documents=%d",
            output_path,
            len(self.valid_document_metadata),
        )

        try:
            for doc_item in self.valid_document_metadata:
                heading_chunks = getattr(doc_item, "heading_chunks", [])
                heading_chunk_count += len(heading_chunks)
                chunked_data.append({
                    "source_id": doc_item.metadata.source_id,
                    "chunks": [
                        {"content": c.page_content,
                         "metadata": ChunkMetadata(
                                chunk_id=doc_item.metadata.source_id + "#" + c.metadata.get("heading"),
                                source_id=doc_item.metadata.source_id,
                                section_title=c.metadata.get("heading"),
                                document_type=doc_item.metadata.document_type,
                                version=doc_item.metadata.version,
                                effective_date=doc_item.metadata.effective_date,
                                chunk_sequence=None,
                                chunk_size=len(c.page_content),
                                access_label=doc_item.metadata.access_label
                         ).model_dump()
                        }
                        for c in heading_chunks
                    ]
                })
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(chunked_data, f, ensure_ascii=False, indent=4, default=str)
        except Exception as error:
            logger.error(
                "chunked_data_write_failed path=%s error_type=%s",
                output_path,
                type(error).__name__,
            )
            raise

        logger.info(
            "chunked_data_write_finished path=%s documents=%d heading_chunks=%d",
            output_path,
            len(chunked_data),
            heading_chunk_count,
        )

    def write_fixed_chunks_to_json(self):
        output_path = self.data_directory / "fixed_chunked_data.json"
        chunked_data = []
        fixed_chunk_count = 0
        logger.info(
            "chunked_data_write_started path=%s documents=%d",
            output_path,
            len(self.valid_document_metadata),
        )

        try:
            for doc_item in self.valid_document_metadata:
                fixed_chunks = getattr(doc_item, "fixed_chunks", [])
                fixed_chunk_count += len(fixed_chunks)
                chunked_data.append({
                    "source_id": doc_item.metadata.source_id,
                    "chunks": [
                        {"content": c.page_content,
                         "metadata": ChunkMetadata(
                                chunk_id=doc_item.metadata.source_id + "#" + str(c.metadata.get("start_index")),
                                source_id=doc_item.metadata.source_id,
                                section_title=c.metadata.get("section_title"),
                                document_type=doc_item.metadata.document_type,
                                version=doc_item.metadata.version,
                                effective_date=doc_item.metadata.effective_date,
                                chunk_sequence=c.metadata.get("chunk_index"),
                                chunk_size=len(c.page_content),
                                access_label=doc_item.metadata.access_label
                         ).model_dump()
                        }
                        for c in fixed_chunks
                    ],
                })
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(chunked_data, f, ensure_ascii=False, indent=4, default=str)
        except Exception as error:
            logger.error(
                "chunked_data_write_failed path=%s error_type=%s",
                output_path,
                type(error).__name__,
            )
            raise

        logger.info(
            "chunked_data_write_finished path=%s documents=%d fixed_chunks=%d",
            output_path,
            len(chunked_data),
            fixed_chunk_count,
        )