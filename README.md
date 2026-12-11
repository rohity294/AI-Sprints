
# BankCRS
## Running the app

```
uv run fastapi dev /src/backend/main.py
```

## Backend database seeding

Before seeding the database, run the app one time to create the `bank.db`, then you can run the seed command.

The seed command clears the existing rows in all SQLModel tables and inserts
starter data: one employee for each role, one customer and account, two
complaints, and three complaint-history entries.

Run it from the `backend` directory:

```powershell
uv run seed-database --yes
```

This is destructive: `--yes` is required. The command uses the database URL
from `DATABASE_URL`, or `sqlite:///./bank.db` when that variable is unset. The
default SQLite path is relative to the current working directory.

## RAG ingestion

The data paths are resolved relative to the backend project, so the command
does not depend on the current working directory:

```powershell
# Run the full pipeline
uv run --project backend rag-ingestion

# Or run individual stages
uv run --project backend rag-ingest-documents
uv run --project backend rag-chunk-documents
uv run --project backend rag-embed-fixed
uv run --project backend rag-embed-heading
```

## MCP service tools

Database and RAG operations are exposed by separate MCP stdio servers. The
RAG tool uses the API's default unfiltered access-label behavior. Run either
server from the `backend` directory:

```powershell
# Complaint, customer, account, and employee tools
uv run bank-mcp-server

# RAG tools
uv run bank-rag-mcp-server
```

The complaint agent connects to both servers automatically.