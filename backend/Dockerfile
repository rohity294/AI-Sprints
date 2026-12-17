# BankCRS backend: FastAPI + agents + MCP stdio servers in one container.
# Build context is the backend/ directory.
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install dependencies first for layer caching. Not --frozen: the
# PostgreSQL driver was added to pyproject.toml after uv.lock was
# generated, so uv resolves it during the image build.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --no-dev --no-install-project

COPY src ./src
COPY data ./data
RUN uv sync --no-dev

# ChromaDB index: if data/chromadb_data is not baked into the image,
# ingestion runs once at container start (needs GEMINI_API_KEY), then
# the API starts. SEED_DATABASE=true seeds demo data on that start only;
# remove the env var after the first successful deploy.
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8080
ENTRYPOINT ["/entrypoint.sh"]
