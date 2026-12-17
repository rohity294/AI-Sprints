# syntax=docker/dockerfile:1
# BankCRS: React frontend + FastAPI backend + agents + MCP stdio
# servers in one container. Build context is the repository root so
# both frontend/ and backend/ are included.

# ---- Frontend build ----
FROM node:22-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM northamerica-northeast2-docker.pkg.dev/gcp-cohort-3/bankcrs/bankcrs:4f818a6 AS chroma-index
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    FRONTEND_DIST=/app/frontend-dist

WORKDIR /app

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN uv sync --no-dev --no-install-project

COPY backend/src ./src
COPY backend/data ./data
RUN uv sync --no-dev

# Bake the ChromaDB index into the image. The Gemini key is supplied
# as a Docker build secret (Cloud Build availableSecrets), so it is
# not stored in any image layer. This layer only depends on backend
# sources/data, so frontend-only changes can reuse it from cache.
COPY --from=chroma-index /app/data/chromadb_data ./data/chromadb_data
# Index copied from pinned prebuilt image; no re-embedding needed.
# Refresh pin after re-running ingestion if policy data changes.
# (see above)

COPY --from=frontend-build /frontend/dist /app/frontend-dist
COPY backend/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8080
ENTRYPOINT ["/entrypoint.sh"]
