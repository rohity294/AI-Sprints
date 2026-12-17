#!/bin/sh
set -e

# ChromaDB index is baked into the image at build time (see Dockerfile).
# Seed demo data only when explicitly requested for a deploy; remove
# SEED_DATABASE after the first successful deploy so later cold starts
# do not reseed.
if [ "$SEED_DATABASE" = "true" ]; then
  echo "SEED_DATABASE=true; seeding database..."
  seed-database --yes || echo "WARNING: database seeding failed."
fi

exec uvicorn backend.main:app --host 0.0.0.0 --port "${PORT:-8080}"
