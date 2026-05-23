# Local Text-to-SQL with Qdrant Edge Semantic Cache

## Overview
This project provides a local-first Text-to-SQL service for SQL Server analytics workloads.
It uses FastAPI for HTTP APIs and a modular LangGraph-style agent flow for intent handling, schema retrieval, SQL generation, SQL safety checks, semantic cache lookup, execution, summarization, and response shaping.
Schema knowledge and semantic cache metadata are stored in local Qdrant persistence (or in-memory fallback), while full query results are saved in local files.
The cache is strict by default (`SQL_CACHE_THRESHOLD=0.97`) to minimize false positives.
The system validates SQL before both cache lookup and execution and blocks all non-SELECT operations.
A built-in mock mode allows the full API flow to run without a real SQL Server.
The codebase is organized into replaceable modules for embeddings, LLM, DB, vector store, cache, and orchestration.

## Architecture
```text
User
  -> FastAPI /query
  -> Agent Flow
      -> Intent Classification
      -> Schema Retrieval (Qdrant)
      -> SQL Generation (LLM)
      -> SQL Safety + Normalization + Table Extraction
      -> Semantic Cache Lookup (Qdrant)
          -> cache hit: load local result file
          -> cache miss: execute SQL Server SELECT
      -> Result Summary
      -> Cache Write (result_pointer metadata in Qdrant)
  -> JSON response
```

## Why Qdrant Edge / Local Qdrant
- Local-first retrieval and semantic cache without external vector infrastructure.
- `schema_chunks` collection supports semantic schema search.
- `query_cache` stores named vectors for query intent and SQL semantics.
- Payload metadata allows strict cache filtering (`stale`, `query_type`, `table_dependencies`).
- `result_pointer` pattern keeps large tabular data outside Qdrant.
- High threshold (`0.97`) reduces false-positive cache hits.

## Features
- FastAPI API endpoints
- Modular Text-to-SQL agent flow
- Schema indexing script
- SQL Server read-only query execution
- Semantic SQL cache with strict threshold
- Local Qdrant persistence / in-memory fallback
- Table-dependency-based cache invalidation
- Local result store with parquet/json fallback
- Pytest coverage for key modules

## Project Structure
```text
local-t2sql-qdrant-edge/
  app/
  scripts/
  config/
  storage/
  tests/
  .env.example
  requirements.txt
  pyproject.toml
  README.md
```

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Windows PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Configuration
Key environment variables:
- `SQLSERVER_MOCK_MODE=true` for local no-DB execution
- `QDRANT_LOCAL_PATH=./storage/qdrant` for local vector persistence
- `EMBEDDING_MODEL` / `EMBEDDING_DIM`
- `AZURE_OPENAI_*` for Azure OpenAI SQL/summarization
- `SQL_CACHE_THRESHOLD=0.97`

## Index Schema
```bash
python scripts/index_schema.py
```

## Run API
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Example Request
```bash
curl -X POST http://localhost:8000/query   -H 'Content-Type: application/json'   -d '{"question":"Show me total sales from Sept 1 to Sept 10 2025 region wise"}'
```

## Example Response
```json
{
  "thread_id": "thread_xxx",
  "answer": "Found 3 rows for: ...",
  "sql": "SELECT TOP 50 ISSUE_DATE...",
  "cache_hit": false,
  "cache_id": "cache_xxx",
  "row_count": 3,
  "preview": [{"ISSUE_DATE": "2025-09-01"}],
  "summary": "Found 3 rows...",
  "errors": []
}
```

## Cache Design
- `query_nl` vector: semantic user-question intent
- `query_sql` vector: normalized SQL semantics
- `result_summary` vector: summary semantics
- `table_dependencies`: compatibility guardrail
- `stale`: hard exclusion flag
- `result_pointer`: file location of stored result rows
- Full result rows are not stored in Qdrant to keep vectors lean and fast

## Cache Invalidation
```bash
curl -X POST http://localhost:8000/cache/invalidate   -H 'Content-Type: application/json'   -d '{"table_name":"COPA_REV_ACC.dbo.VW_FR_Sales_Structure"}'
```

## SQL Safety
The safety validator blocks non-SELECT and dangerous SQL including `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `EXEC`, `GRANT`, and `REVOKE`, and blocks multi-statement payloads and dynamic SQL patterns.

## Testing
```bash
pytest
```

## Troubleshooting
- ODBC driver errors: install `ODBC Driver 18 for SQL Server`.
- SQL Server connection errors: verify host/port/user/password and TLS flags.
- Qdrant local storage issues: ensure `storage/qdrant` is writable.
- Embedding download failures: verify internet access or use fallback hashing mode.
- Azure OpenAI errors: verify endpoint, key, deployment, and API version.

## Production Notes
- Add CDC-driven invalidation.
- Add tenant identifiers for multi-tenant environments.
- Monitor cache precision and misses.
- Tune `SQL_CACHE_THRESHOLD` using production traces.
- Move result files to S3/Blob in production.
- Add tracing/metrics/log aggregation.

## Mock Mode Sample Questions
1. Show me region wise sales from Sept 1st to Sept 10th 2025
2. Show me total sales from November 2024
3. Give me weekly sales from December 2024 to February 2025
4. Show me flown revenue for December 1st 2024
5. Show me forecast revenue for next month

## License
MIT
