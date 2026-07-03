# SQLRouter — Local Text-to-SQL with Qdrant Semantic Cache

A local-first Text-to-SQL service for SQL Server analytics workloads.  
FastAPI handles HTTP; a modular agent pipeline covers intent classification, schema retrieval, SQL generation, safety validation, semantic cache lookup, execution, summarisation, and response shaping.  
Schema knowledge and cache metadata are stored in local Qdrant persistence (or an in-memory fallback); large result sets are written to local files.

---

## Architecture

```text
POST /query
  └─▶ Agent pipeline
        ├─ Intent classification
        ├─ Schema retrieval     (Qdrant – schema_chunks)
        ├─ SQL generation       (Azure OpenAI / fallback)
        ├─ SQL safety + NOLOCK + normalisation
        ├─ Semantic cache lookup (Qdrant – query_cache, threshold 0.97)
        │     ├─ cache hit  → load result file
        │     └─ cache miss → execute SQL Server SELECT
        ├─ Result summarisation (LLM)
        └─ Cache write          (result_pointer metadata in Qdrant)
  └─▶ JSON response
```

---

## Features

| Feature | Detail |
|---|---|
| Text-to-SQL | Azure OpenAI (GPT-4o) or rule-based fallback |
| Vector store | Local Qdrant persistence or in-memory fallback |
| Semantic cache | Dual-vector (NL + SQL) with strict 0.97 threshold |
| SQL safety | Blocks all non-SELECT, DML, DDL, and dynamic SQL patterns |
| Schema indexing | REST endpoint + standalone script |
| Mock mode | Full API flow without a real SQL Server connection |
| Result storage | Parquet (primary) with JSON fallback |
| Cache invalidation | Table-dependency-based stale marking |

---

## Project Structure

```text
sqlrouter/
├── app/
│   ├── agent/          # LangGraph-style pipeline (graph, state, nodes, prompts)
│   ├── api/            # FastAPI route handlers
│   ├── cache/          # Result store, invalidation, prewarm
│   ├── db/             # SQL Server client + schema reader
│   ├── embeddings/     # Sentence-Transformers wrapper (hash fallback)
│   ├── llm/            # Azure OpenAI + base abstraction
│   ├── models/         # Pydantic request / response models
│   ├── sql/            # Safety validator, normaliser, NOLOCK, table extractor
│   ├── utils/          # Logging, IDs, timestamps
│   ├── vector/         # Qdrant + in-memory vector store, schema/cache stores
│   ├── config.py       # Pydantic Settings (env-file aware)
│   └── main.py         # FastAPI app factory
├── config/
│   └── business_rules.yaml
├── scripts/
│   ├── index_schema.py # Standalone schema indexer
│   └── run_dev.py      # Dev server launcher
├── storage/
│   ├── qdrant/         # Local Qdrant data files
│   └── results/        # Cached query result files (parquet/json)
├── tests/
├── .env.example
├── pyproject.toml
└── requirements.txt
```

---

## Setup

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env as needed
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

---

## Configuration

All settings are read from environment variables (or `.env`).

| Variable | Default | Description |
|---|---|---|
| `SQLSERVER_MOCK_MODE` | `true` | Run without a real SQL Server |
| `SQLSERVER_HOST` | `localhost` | SQL Server hostname |
| `SQLSERVER_PORT` | `1433` | SQL Server port |
| `SQLSERVER_DATABASE` | `COPA_REV_ACC` | Target database |
| `SQLSERVER_USER` | _(empty)_ | Login username |
| `SQLSERVER_PASSWORD` | _(empty)_ | Login password |
| `SQLSERVER_DRIVER` | `ODBC Driver 18 for SQL Server` | ODBC driver name |
| `SQLSERVER_TRUST_CERT` | `yes` | Trust server certificate |
| `SQLSERVER_ENCRYPT` | `no` | Encrypt connection |
| `SQLSERVER_TIMEOUT` | `60` | Connection timeout (seconds) |
| `QDRANT_LOCAL_PATH` | `./storage/qdrant` | Qdrant persistence directory |
| `QDRANT_COLLECTION_SCHEMA` | `schema_chunks` | Schema vector collection |
| `QDRANT_COLLECTION_CACHE` | `query_cache` | Cache vector collection |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | HuggingFace model name |
| `EMBEDDING_DIM` | `384` | Embedding dimensionality |
| `LLM_PROVIDER` | `azure_openai` | LLM backend |
| `AZURE_OPENAI_ENDPOINT` | _(empty)_ | Azure OpenAI resource URL |
| `AZURE_OPENAI_API_KEY` | _(empty)_ | Azure OpenAI API key |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | _(empty)_ | Deployment / model name |
| `AZURE_OPENAI_API_VERSION` | `2024-08-01-preview` | API version |
| `SQL_CACHE_THRESHOLD` | `0.97` | Minimum combined score for cache hit |
| `SCHEMA_TOP_K` | `12` | Schema chunks retrieved per query |
| `MAX_RESULT_ROWS` | `500` | Maximum rows fetched from SQL Server |
| `RESULT_PREVIEW_ROWS` | `20` | Preview rows returned in response |

---

## Index Schema

Populate the `schema_chunks` Qdrant collection before running queries:

```bash
python scripts/index_schema.py
```

Or call the REST endpoint:

```bash
curl -X POST http://localhost:8000/schema/reindex
```

---

## Run the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the convenience script:

```bash
python scripts/run_dev.py
```

---

## API Reference

### `GET /health`

```json
{
  "status": "ok",
  "sqlserver": "ok",
  "qdrant": "ok",
  "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
  "version": "0.1.0"
}
```

### `POST /query`

**Request**

```json
{ "question": "Show me total sales from Sept 1 to Sept 10 2025 region wise" }
```

**Response**

```json
{
  "thread_id": "thread_abc123",
  "answer": "Found 3 rows for your query. APAC led with $1,200 on 2025-09-01.",
  "sql": "SELECT TOP 50 ISSUE_DATE, REGION_DESC, SUM(NET_SALES_USD) AS NET_SALES_USD FROM COPA_REV_ACC.dbo.VW_FR_Sales_Structure WITH (NOLOCK) WHERE ISSUE_DATE >= '2025-09-01' AND ISSUE_DATE < DATEADD(DAY, 1, '2025-09-10') GROUP BY ISSUE_DATE, REGION_DESC",
  "cache_hit": false,
  "cache_id": "cache_xyz",
  "row_count": 3,
  "preview": [
    { "ISSUE_DATE": "2025-09-01", "REGION_DESC": "APAC", "NET_SALES_USD": 1200.0 }
  ],
  "summary": "Found 3 rows...",
  "errors": []
}
```

### `POST /cache/invalidate`

```bash
curl -X POST http://localhost:8000/cache/invalidate \
  -H 'Content-Type: application/json' \
  -d '{"table_name": "COPA_REV_ACC.dbo.VW_FR_Sales_Structure"}'
```

### `POST /cache/purge`

Deletes all entries marked stale.

### `GET /cache/stats`

Returns active/stale entry counts and top tables by hit count.

### `POST /schema/reindex`

Re-indexes schema chunks and business rules into Qdrant.

---

## SQL Safety

The validator blocks:

- Non-SELECT statements: `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`
- Execution: `EXEC`, `EXECUTE`, `xp_*` extended procedures, `sp_*` stored procedures
- Permissions: `GRANT`, `REVOKE`
- Dynamic SQL: `DECLARE`, `SET @variable`
- Multi-statement payloads (`;` before the final character)
- SQL comments (`--`, `/* */`)

---

## Cache Design

Each cache entry stores three named vectors:

| Vector | Semantic meaning |
|---|---|
| `query_nl` | Natural-language question intent |
| `query_sql` | Normalised SQL semantics |
| `result_summary` | LLM-generated result summary |

A hit requires a weighted score ≥ `SQL_CACHE_THRESHOLD` (default `0.97`) **and** identical `table_dependencies`.  
Full result rows are stored in local files (parquet/json); only the file path (`result_pointer`) is kept in Qdrant.

---

## Mock Mode Sample Questions

1. Show me region-wise sales from 1 Sept to 10 Sept 2025
2. Show me total sales from November 2024
3. Give me weekly sales from December 2024 to February 2025
4. Show me flown revenue for 1 December 2024
5. Show me forecast revenue for next month

---

## Testing

```bash
pytest -q
```

The full suite (30 tests) passes against the local, in-memory, and real Qdrant-backed code paths. End-to-end verification (schema indexing, `/query` cache miss + hit, `/cache/invalidate`, `/cache/purge`, `/cache/stats`) has been run against a real local Qdrant persistence store, not just the in-memory fallback used by the unit tests.

---

## Troubleshooting

| Symptom | Resolution |
|---|---|
| ODBC driver error | Install `ODBC Driver 18 for SQL Server` |
| SQL Server connection refused | Verify `SQLSERVER_HOST`, port, credentials, and TLS flags |
| Qdrant storage error | Ensure `storage/qdrant` directory is writable |
| Embedding download failure | Set `local_files_only=False` or use hash-fallback mode |
| Azure OpenAI 401 / 404 | Verify endpoint URL, API key, deployment name, and API version |
| Cache false positives | Lower `SQL_CACHE_THRESHOLD` (e.g., `0.95`) |
| `Point id ... is not a valid UUID` | Real Qdrant instances require point IDs to be a UUID or unsigned integer; IDs are generated as UUIDs via `app/utils/ids.py::new_point_id` |
| `QdrantClient object has no attribute 'search'` | Upgrade to `qdrant-client>=1.10` — newer releases removed the deprecated `search` method in favor of `query_points` |

---

## Production Notes

- Replace local Qdrant with a managed Qdrant cluster or Qdrant Cloud for HA.
- Move result files to object storage (S3 / Azure Blob) and update `ResultStore`.
- Add CDC-driven (Change Data Capture) cache invalidation tied to your ETL pipeline.
- Add multi-tenant support: include a `tenant_id` filter in cache and schema lookups.
- Instrument with OpenTelemetry (traces + metrics) and ship logs to a log aggregator.
- Tune `SQL_CACHE_THRESHOLD` using production hit/miss traces.
- Secure the API with an authentication middleware (API key or OAuth2).
- Add rate limiting to the `/query` endpoint.

---

## License

MIT
