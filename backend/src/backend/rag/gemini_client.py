import os

from google import genai
from google.genai.types import EmbedContentResponse, GenerateContentResponse

EMBEDDING_MODEL = "gemini-embedding-2"
GENERATION_MODEL = "gemini-3.1-flash-lite"

class GeminiClient:
    def __init__(self) -> None:
        self._client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.embedding_model = EMBEDDING_MODEL
        self.generation_model = GENERATION_MODEL

    def embed_content(
        self,
        *,
        model: str = EMBEDDING_MODEL,
        contents: str,
    ) -> EmbedContentResponse:
        return self._client.models.embed_content(model=model, contents=contents)

    def generate_content(
        self,
        *,
        model: str = GENERATION_MODEL,
        contents: str,
    ) -> GenerateContentResponse:
        return self._client.models.generate_content(model=model, contents=contents)

