import json

from fastmcp import FastMCP
from backend.rag.metadata_models import DocumentType
from backend.rag.retrieval_service import RetrievalService, PromptResult

mcp_server = FastMCP("Bank RAG")
retrieval_service = RetrievalService()

@mcp_server.tool
def ask_rag_tool(
    question: str,
) -> PromptResult:
    """
    Answer a question using relevant content from the bank knowledge base.

    Retrieves up to 5 relevant document chunks and uses them to generate
    a concise, context-grounded answer. The result includes the answer and
    supporting retrieved chunks; if the context does not contain the answer,
    the response indicates that it is unknown.

    Args:
        question: A natural-language question about information in the knowledge base.
    """
    result = retrieval_service.submit_prompt(
        question,
        rerank=False,
        top_k=5
    )
    return result