# syntax=docker/dockerfile:1
# BankCRS backend: FastAPI + agents + MCP stdio servers in one container.
# Build context is the backend/ directory.
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --no-dev --no-install-project

COPY src ./src
COPY data ./data
RUN uv sync --no-dev

# Bake the ChromaDB index into the image. The Gemini key is supplied
# as a Docker build secret (Cloud Build availableSecrets), so it is
# not stored in any image layer. Ingestion at container start would
# exceed the Cloud Run startup probe and races with app startup.
RUN --mount=type=secret,id=gemini_api_key \
    GEMINI_API_KEY="$(cat /run/secrets/gemini_api_key)" \
    GOOGLE_API_KEY="$(cat /run/secrets/gemini_api_key)" \
    rag-ingestion

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8080
ENTRYPOINT ["/entrypoint.sh"]
