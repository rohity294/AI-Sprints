#!/bin/sh
set -e

# Seed demo data only when explicitly requested for a deploy.
# Remove SEED_DATABASE after the first successful deploy so later
# cold starts do not reseed.
if [ "$SEED_DATABASE" = "true" ]; then
  echo "SEED_DATABASE=true; seeding database..."
  seed-database --yes || echo "WARNING: database seeding failed."
fi

# Build the ChromaDB index in the background if it is not in the image.
# Ingestion takes several minutes (embedding API calls), which would
# exceed the Cloud Run startup probe if run before uvicorn. The API
# starts immediately; RAG search becomes available once ingestion
# finishes on that instance.
if [ ! -d /app/data/chromadb_data ] || [ -z "$(ls -A /app/data/chromadb_data 2>/dev/null)" ]; then
  echo "ChromaDB index not found; running document ingestion in background..."
  (rag-ingestion || echo "WARNING: document ingestion failed; RAG search may be unavailable.") &
fi

exec uvicorn backend.main:app --host 0.0.0.0 --port "${PORT:-8080}"
