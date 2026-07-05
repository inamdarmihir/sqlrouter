<div align="center">

# 🧠 SQLRouter

### Local-First Text-to-SQL Engine with Qdrant Semantic Cache

**Turn plain English into safe, cached SQL Server queries — with zero cloud lock-in.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-latest-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-agent-orange?logo=langchain&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![Qdrant](https://img.shields.io/badge/Qdrant-vector--store-DC143C?logo=qdrant&logoColor=white)](https://qdrant.tech/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-30%20passing-brightgreen?logo=pytest)](tests/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Azure OpenAI](https://img.shields.io/badge/Azure_OpenAI-GPT--4o-0078D4?logo=microsoft-azure&logoColor=white)](https://azure.microsoft.com/en-us/products/ai-services/openai-service)

<br/>

*SQLRouter is an edge-deployable, privacy-friendly Text-to-SQL service that converts natural language questions into validated, safe SQL Server queries — and caches the results semantically so identical or near-identical questions never hit the database twice.*

</div>

---

## 📋 Table of Contents

- [Introduction](#-introduction)
- [Why SQLRouter?](#-why-sqlrouter)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Compatibility Matrix](#-compatibility-matrix)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Project Structure](#-project-structure)
- [Configuration](#-configuration)
- [Environment Variables](#-environment-variables)
- [Usage](#-usage)
- [API Documentation](#-api-documentation)
- [Examples](#-examples)
- [Docker](#-docker)
- [Testing](#-testing)
- [CI/CD](#-cicd)
- [Performance](#-performance)
- [Security](#-security)
- [Logging & Monitoring](#-logging--monitoring)
- [FAQ](#-faq)
- [Troubleshooting](#-troubleshooting)
- [Roadmap](#-roadmap)
- [Changelog](#-changelog)
- [Contributing](#-contributing)
- [License](#-license)
- [Acknowledgements](#-acknowledgements)
- [Maintainers & Community](#-maintainers--community)

---

## 🚀 Introduction

**SQLRouter** is a production-ready, local-first Text-to-SQL microservice built for SQL Server analytics workloads. It combines a modular LangGraph agent pipeline with a Qdrant-powered semantic cache to deliver fast, accurate, and safe natural language querying — entirely on your infrastructure.

The agent pipeline handles every step autonomously: intent classification, schema context retrieval, SQL generation, multi-layer safety validation, semantic cache lookup, execution, result summarisation, and response shaping. No cloud dependencies required.

---

## 💡 Why SQLRouter?

Most Text-to-SQL solutions send your schema and data to external LLM APIs, creating latency, cost, and compliance concerns. SQLRouter is designed differently:

| Problem | SQLRouter's Answer |
|---|---|
| Cloud API costs per query | Local embedding model + semantic cache eliminates redundant LLM calls |
| Schema leakage to SaaS LLMs | Schema stays in local Qdrant; only the question leaves the network |
| Dangerous SQL generation | Multi-layer safety validator blocks all non-SELECT patterns |
| Repeated queries hit the database | Dual-vector semantic cache with 0.97 score threshold |
| Hard to deploy on-prem | Single FastAPI process, no external services required |
| Vendor lock-in | Swap LLM provider via `LLM_PROVIDER` env var |

---

## ✨ Key Features

| Feature | Description |
|---|---|
| **Text-to-SQL** | Converts natural language to SQL using Azure OpenAI (GPT-4o) or a rule-based fallback |
| **Semantic Cache** | Dual-vector (NL + SQL) cache with configurable similarity threshold (default: 0.97) |
| **SQL Safety Validator** | Blocks all non-SELECT, DML, DDL, dynamic SQL, comments, and multi-statement payloads |
| **Schema Retrieval** | Vector-based schema chunk retrieval — only relevant table/column context is sent to the LLM |
| **Business Rules** | YAML-configurable domain rules injected into every SQL generation prompt |
| **Mock Mode** | Full API flow without a real SQL Server — ideal for development and CI |
| **Result Storage** | Parquet (primary) with JSON fallback; result pointers stored in Qdrant |
| **Cache Invalidation** | Table-dependency-based stale marking + bulk purge endpoint |
| **Local Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` with hash-based fallback if model unavailable |
| **NOLOCK Injection** | Automatically appends `WITH (NOLOCK)` hints to reduce lock contention |
| **Schema Indexing** | REST endpoint (`POST /schema/reindex`) and standalone CLI script |
| **Health Endpoint** | Liveness probe with component-level status for SQL Server, Qdrant, and embedding model |

---

## 🏗️ Architecture

### System Overview

```mermaid
graph TD
    Client["HTTP Client"] -->|POST /query| API["FastAPI\n/query endpoint"]
    API --> Graph["T2SQLGraph\n(Agent Pipeline)"]

    Graph --> Classify["1. Intent Classification"]
    Classify -->|not analytics| FinalReject["Final Response\n(error)"]
    Classify -->|analytics| Schema["2. Schema Retrieval\n(Qdrant: schema_chunks)"]

    Schema --> GenSQL["3. SQL Generation\n(Azure OpenAI / fallback)"]
    GenSQL --> Validate["4. SQL Safety Validation\n+ NOLOCK Injection\n+ Normalisation"]
    Validate -->|invalid| FinalError["Final Response\n(validation error)"]
    Validate --> CacheLookup["5. Semantic Cache Lookup\n(Qdrant: query_cache, threshold 0.97)"]

    CacheLookup -->|cache hit| LoadFile["Load Result File\n(Parquet / JSON)"]
    CacheLookup -->|cache miss| ExecSQL["6. Execute SQL Server SELECT"]

    LoadFile --> Summarise["7. Result Summarisation\n(LLM)"]
    ExecSQL --> Summarise
    Summarise --> CacheWrite["8. Cache Write\n(result_pointer metadata in Qdrant)"]
    CacheWrite --> FinalOK["Final Response\n(JSON)"]

    style API fill:#009688,color:#fff
    style Graph fill:#1565C0,color:#fff
    style CacheLookup fill:#DC143C,color:#fff
    style ExecSQL fill:#F57F17,color:#fff
```

### Semantic Cache Design

```mermaid
graph LR
    Q["Natural Language\nQuestion"] -->|embed| NL["query_nl vector"]
    SQL["Generated SQL\n(normalised)"] -->|embed| SQLV["query_sql vector"]
    Summary["LLM Result\nSummary"] -->|embed| SV["result_summary vector"]

    NL & SQLV & SV -->|upsert| QD["Qdrant Collection\nquery_cache"]
    QD -->|search, threshold 0.97| Score["Weighted Combined\nScore"]
    Score -->|hit| File["Result File\n(Parquet / JSON)"]
    Score -->|miss| DB["SQL Server"]
```

### Request Sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant F as FastAPI
    participant A as Agent Pipeline
    participant Q as Qdrant
    participant L as LLM
    participant D as SQL Server

    C->>F: POST /query {"question": "..."}
    F->>A: graph.run(question)
    A->>A: classify_intent()
    A->>Q: retrieve_schema_context() → top-K chunks
    A->>L: generate_sql(schema_context)
    A->>A: validate_sql() + inject NOLOCK
    A->>Q: semantic_cache_lookup()
    alt Cache Hit
        Q-->>A: result_pointer
        A->>A: load result file
    else Cache Miss
        A->>D: execute SELECT
        D-->>A: rows (up to MAX_RESULT_ROWS)
        A->>L: summarize_result()
        A->>Q: cache_write(pointer)
    end
    A-->>F: final_answer dict
    F-->>C: QueryResponse JSON
```

---

## 🛠️ Tech Stack

| Component | Technology | Version |
|---|---|---|
| HTTP Framework | [FastAPI](https://fastapi.tiangolo.com/) | latest |
| ASGI Server | [Uvicorn](https://www.uvicorn.org/) | latest |
| Agent Pipeline | [LangGraph](https://github.com/langchain-ai/langgraph) + [LangChain](https://python.langchain.com/) | latest |
| LLM | [Azure OpenAI](https://azure.microsoft.com/en-us/products/ai-services/openai-service) (GPT-4o) | 2024-08-01-preview |
| Vector Store | [Qdrant](https://qdrant.tech/) | ≥ 1.10 |
| Embedding Model | [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | local |
| SQL Parsing | [SQLGlot](https://github.com/tobymao/sqlglot) + [sqlparse](https://github.com/andialbrecht/sqlparse) | latest |
| Data Validation | [Pydantic v2](https://docs.pydantic.dev/) | v2 |
| Settings | [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | latest |
| Data Storage | [Pandas](https://pandas.pydata.org/) + [PyArrow](https://arrow.apache.org/docs/python/) (Parquet) | latest |
| Database Driver | [pyodbc](https://github.com/mkleehammer/pyodbc) + [SQLAlchemy](https://www.sqlalchemy.org/) | latest |
| Testing | [pytest](https://pytest.org/) + [httpx](https://www.python-httpx.org/) | latest |
| Runtime | Python | ≥ 3.10 |

---

## 🔀 Compatibility Matrix

| SQLRouter | Python | qdrant-client | FastAPI | SQL Server |
|---|---|---|---|---|
| 0.1.x | 3.10, 3.11, 3.12 | ≥ 1.10 | latest | 2017, 2019, 2022 |

> **Note:** `qdrant-client < 1.10` removed the deprecated `search()` method in favour of `query_points()`. Always use `qdrant-client >= 1.10`.

---

## 📦 Installation

### Prerequisites

- Python ≥ 3.10
- [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) (for live SQL Server mode)
- Git

### Linux / macOS

```bash
git clone https://github.com/inamdarmihir/sqlrouter.git
cd sqlrouter
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Windows (PowerShell)

```powershell
git clone https://github.com/inamdarmihir/sqlrouter.git
cd sqlrouter
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

### Verify Installation

```bash
python -c "from app.config import get_settings; print(get_settings().app_name)"
# local-t2sql-qdrant-edge
```

---

## ⚡ Quick Start

**Get a running API in 3 steps with full mock mode (no SQL Server or Azure OpenAI required):**

**1. Install dependencies and copy configuration:**

```bash
pip install -r requirements.txt
cp .env.example .env
```

**2. Index the schema** (populates the `schema_chunks` Qdrant collection):

```bash
python scripts/index_schema.py
```

**3. Start the API server:**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**4. Send your first query:**

```bash
curl -s -X POST http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "Show me total sales from September 2025 region wise"}' | python -m json.tool
```

Expected response:

```json
{
  "thread_id": "thread_abc123",
  "answer": "Found 3 rows for your query. APAC led with $1,200 on 2025-09-01.",
  "sql": "SELECT TOP 50 ISSUE_DATE, REGION_DESC, SUM(NET_SALES_USD) AS NET_SALES_USD FROM COPA_REV_ACC.dbo.VW_FR_Sales_Structure WITH (NOLOCK) WHERE ...",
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

---

## 📁 Project Structure

```text
sqlrouter/
├── app/
│   ├── agent/                   # LangGraph-style agent pipeline
│   │   ├── graph.py             # T2SQLGraph: pipeline orchestrator + singleton
│   │   ├── state.py             # AgentState TypedDict
│   │   ├── prompts.py           # LLM prompt templates
│   │   └── nodes/               # One module per pipeline stage
│   │       ├── classify.py      # Intent classification
│   │       ├── retrieve_schema.py
│   │       ├── generate_sql.py
│   │       ├── validate_sql.py
│   │       ├── cache_lookup.py
│   │       ├── execute_sql.py
│   │       ├── summarize.py
│   │       ├── cache_write.py
│   │       └── final_response.py
│   ├── api/                     # FastAPI route handlers
│   │   ├── routes_query.py      # POST /query
│   │   ├── routes_cache.py      # POST /cache/invalidate, /cache/purge, GET /cache/stats
│   │   ├── routes_health.py     # GET /health
│   │   └── routes_schema.py     # POST /schema/reindex
│   ├── cache/                   # Result store, invalidation, prewarm
│   ├── db/                      # SQL Server client + schema reader
│   ├── embeddings/              # Sentence-Transformers wrapper (hash fallback)
│   ├── llm/                     # Azure OpenAI + base abstraction + factory
│   ├── models/                  # Pydantic request/response models
│   ├── sql/                     # Safety validator, normaliser, NOLOCK, table extractor
│   ├── utils/                   # Logging, IDs, timestamps
│   ├── vector/                  # Qdrant + in-memory store, schema/cache stores
│   ├── config.py                # Pydantic Settings (env-file aware)
│   └── main.py                  # FastAPI app factory
├── config/
│   └── business_rules.yaml      # Domain-specific SQL generation rules
├── scripts/
│   ├── index_schema.py          # Standalone schema indexer
│   └── run_dev.py               # Dev server launcher
├── storage/
│   ├── qdrant/                  # Local Qdrant persistence directory
│   └── results/                 # Cached query result files (parquet/json)
├── tests/
│   ├── test_api_contract.py
│   ├── test_cache_lookup.py
│   ├── test_result_store.py
│   ├── test_sql_normalizer.py
│   ├── test_sql_safety.py
│   └── test_table_extractor.py
├── .env.example
├── pyproject.toml
└── requirements.txt
```

---

## ⚙️ Configuration

All configuration is driven by environment variables (loaded from `.env` via `pydantic-settings`). Copy `.env.example` to `.env` and edit as needed.

### Minimal Configuration (Mock Mode)

```bash
# No SQL Server or Azure OpenAI credentials needed
SQLSERVER_MOCK_MODE=true
LLM_PROVIDER=azure_openai   # falls back to rule-based if credentials are absent
```

### Production Configuration

```bash
SQLSERVER_MOCK_MODE=false
SQLSERVER_HOST=your-sql-server.database.windows.net
SQLSERVER_USER=your_user
SQLSERVER_PASSWORD=your_password
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your_api_key
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
```

### Business Rules

Domain-specific SQL rules are defined in `config/business_rules.yaml` and injected into every SQL generation prompt:

```yaml
business_rules:
  - name: sales_view_mapping
    text: "Sales queries should use COPA_REV_ACC.dbo.VW_FR_Sales_Structure. The date column is ISSUE_DATE. The primary sales metric is NET_SALES_USD."

  - name: flown_revenue_mapping
    text: "Flown revenue queries should use COPA_REV_ACC.dbo.VW_FR_flown_Structure."
```

Add, edit, or remove rules — then call `POST /schema/reindex` to apply changes without restarting the service.

---

## 🌐 Environment Variables

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `local-t2sql-qdrant-edge` | Application name |
| `APP_ENV` | `local` | Deployment environment (`local`, `staging`, `production`) |
| `API_HOST` | `0.0.0.0` | Bind address |
| `API_PORT` | `8000` | Bind port |
| `LOG_LEVEL` | `INFO` | Log verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| **SQL Server** | | |
| `SQLSERVER_MOCK_MODE` | `true` | Skip real SQL Server connection |
| `SQLSERVER_HOST` | `localhost` | SQL Server hostname or IP |
| `SQLSERVER_PORT` | `1433` | SQL Server port |
| `SQLSERVER_DATABASE` | `COPA_REV_ACC` | Target database name |
| `SQLSERVER_USER` | _(empty)_ | SQL login username |
| `SQLSERVER_PASSWORD` | _(empty)_ | SQL login password |
| `SQLSERVER_DRIVER` | `ODBC Driver 18 for SQL Server` | ODBC driver name |
| `SQLSERVER_TRUST_CERT` | `yes` | Trust server certificate (`yes`/`no`) |
| `SQLSERVER_ENCRYPT` | `no` | Encrypt connection (`yes`/`no`) |
| `SQLSERVER_TIMEOUT` | `60` | Connection timeout in seconds |
| **Qdrant** | | |
| `QDRANT_MODE` | `local` | `local` (disk-based) or `memory` |
| `QDRANT_LOCAL_PATH` | `./storage/qdrant` | Local persistence directory |
| `QDRANT_COLLECTION_SCHEMA` | `schema_chunks` | Collection for schema embeddings |
| `QDRANT_COLLECTION_CACHE` | `query_cache` | Collection for semantic cache |
| **Embeddings** | | |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | HuggingFace model identifier |
| `EMBEDDING_DIM` | `384` | Embedding vector dimensionality |
| **LLM** | | |
| `LLM_PROVIDER` | `azure_openai` | LLM backend (`azure_openai`) |
| `AZURE_OPENAI_ENDPOINT` | _(empty)_ | Azure OpenAI resource URL |
| `AZURE_OPENAI_API_KEY` | _(empty)_ | Azure OpenAI API key |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | _(empty)_ | Model deployment name (e.g. `gpt-4o`) |
| `AZURE_OPENAI_API_VERSION` | `2024-08-01-preview` | API version string |
| **Query Behaviour** | | |
| `SQL_CACHE_THRESHOLD` | `0.97` | Minimum combined similarity score for cache hit |
| `SCHEMA_TOP_K` | `12` | Number of schema chunks retrieved per query |
| `MAX_RESULT_ROWS` | `500` | Maximum rows fetched from SQL Server |
| `RESULT_PREVIEW_ROWS` | `20` | Preview rows included in the API response |

---

## 📖 Usage

### Python SDK (direct)

```python
from app.agent.graph import get_graph

graph = get_graph()

# First call — cache miss, executes SQL
result = graph.run("Show me total sales from September 2025 by region")
print(result["answer"])
print(result["sql"])
print(result["cache_hit"])  # False

# Second call — cache hit (score >= 0.97)
result2 = graph.run("Total sales for September 2025, grouped by region")
print(result2["cache_hit"])  # True
```

### Index Schema (CLI)

```bash
# Index all schema chunks and business rules into Qdrant
python scripts/index_schema.py
```

### Start Dev Server (CLI)

```bash
# Convenience wrapper around uvicorn
python scripts/run_dev.py
```

### Cache Management (CLI)

```bash
# Invalidate cache entries dependent on a specific table
curl -X POST http://localhost:8000/cache/invalidate \
  -H 'Content-Type: application/json' \
  -d '{"table_name": "COPA_REV_ACC.dbo.VW_FR_Sales_Structure"}'

# Purge all stale cache entries
curl -X POST http://localhost:8000/cache/purge

# View cache statistics
curl http://localhost:8000/cache/stats
```

---

## 📡 API Documentation

Interactive documentation is available at:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service liveness + component status |
| `POST` | `/query` | Natural language → SQL → results |
| `POST` | `/cache/invalidate` | Mark cache entries for a table as stale |
| `POST` | `/cache/purge` | Delete all stale cache entries |
| `GET` | `/cache/stats` | Active/stale counts and top tables by hits |
| `POST` | `/schema/reindex` | Re-index schema and business rules into Qdrant |

---

### `GET /health`

Returns service health including component-level status.

**Response `200 OK`:**

```json
{
  "status": "ok",
  "sqlserver": "ok",
  "qdrant": "ok",
  "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
  "version": "0.1.0"
}
```

---

### `POST /query`

Convert a natural language question into SQL, execute it, and return results.

**Request body:**

| Field | Type | Required | Description |
|---|---|---|---|
| `question` | `string` | ✅ | Natural language analytics question |
| `thread_id` | `string` | ❌ | Optional conversation thread identifier |

**Request:**

```json
{
  "question": "Show me total sales from Sept 1 to Sept 10 2025 region wise"
}
```

**Response `200 OK`:**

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

**Response fields:**

| Field | Type | Description |
|---|---|---|
| `thread_id` | `string` | Conversation thread ID |
| `answer` | `string` | Natural language summary of results |
| `sql` | `string` | The executed SQL query |
| `cache_hit` | `bool` | Whether results came from cache |
| `cache_id` | `string \| null` | Cache entry identifier |
| `row_count` | `integer` | Total rows returned |
| `preview` | `array` | First `RESULT_PREVIEW_ROWS` rows |
| `summary` | `string` | LLM-generated result summary |
| `errors` | `array` | List of error messages (empty on success) |

---

### `POST /cache/invalidate`

Mark all cache entries that depend on a given table as stale.

**Request:**

```json
{ "table_name": "COPA_REV_ACC.dbo.VW_FR_Sales_Structure" }
```

**Response:**

```json
{ "table_name": "COPA_REV_ACC.dbo.VW_FR_Sales_Structure", "invalidated_count": 12 }
```

---

### `POST /cache/purge`

Delete all cache entries previously marked stale.

**Response:**

```json
{ "purged_count": 12 }
```

---

### `GET /cache/stats`

Return active/stale entry counts and the top tables by cache hit count.

**Response:**

```json
{
  "active_count": 48,
  "stale_count": 0,
  "top_tables": [
    { "table": "COPA_REV_ACC.dbo.VW_FR_Sales_Structure", "hits": 120 }
  ]
}
```

---

### `POST /schema/reindex`

Re-index all schema chunks and business rules from `config/business_rules.yaml` into Qdrant.

**Response:**

```json
{ "indexed_count": 42 }
```

---

## 💻 Examples

### Example 1 — Sales Analytics

```bash
curl -s -X POST http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "Show me region-wise sales from 1 Sept to 10 Sept 2025"}' \
  | python -m json.tool
```

### Example 2 — Monthly Aggregation

```bash
curl -s -X POST http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "Show me total sales from November 2024"}' \
  | python -m json.tool
```

### Example 3 — Weekly Trend

```bash
curl -s -X POST http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "Give me weekly sales from December 2024 to February 2025"}' \
  | python -m json.tool
```

### Example 4 — Flown Revenue

```bash
curl -s -X POST http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "Show me flown revenue for 1 December 2024"}' \
  | python -m json.tool
```

### Example 5 — Forecast Revenue

```bash
curl -s -X POST http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "Show me forecast revenue for next month"}' \
  | python -m json.tool
```

### Example 6 — Python (requests)

```python
import requests

BASE_URL = "http://localhost:8000"

# Run a query
response = requests.post(f"{BASE_URL}/query", json={
    "question": "What are the top 5 regions by sales in Q3 2025?"
})
data = response.json()
print(data["answer"])
print(f"Cache hit: {data['cache_hit']}")
print(f"SQL: {data['sql']}")

# Check health
health = requests.get(f"{BASE_URL}/health").json()
print(health)
```

---

## 🐳 Docker

> **Note:** A `Dockerfile` and `docker-compose.yml` are not yet included in the repository. The following is the recommended configuration.

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install ODBC driver (for live SQL Server mode)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl gnupg unixodbc-dev \
    && curl -sSL https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
    && curl -sSL https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

VOLUME ["/app/storage"]

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
version: "3.9"

services:
  sqlrouter:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./storage:/app/storage
      - ./.env:/app/.env:ro
    environment:
      - SQLSERVER_MOCK_MODE=true
      - QDRANT_LOCAL_PATH=/app/storage/qdrant
    restart: unless-stopped

  # Optional: standalone Qdrant for production HA
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage
    restart: unless-stopped

volumes:
  qdrant_data:
```

**Start with Docker Compose:**

```bash
docker compose up --build
```

**Index schema after startup:**

```bash
curl -X POST http://localhost:8000/schema/reindex
```

---

## 🧪 Testing

The full test suite (30 tests) covers SQL safety, cache lookup, result storage, API contracts, normalisation, and table extraction.

### Run All Tests

```bash
pytest -q
```

### Run a Specific Test Module

```bash
pytest tests/test_sql_safety.py -v
pytest tests/test_api_contract.py -v
pytest tests/test_cache_lookup.py -v
```

### Test Coverage

```bash
pip install pytest-cov
pytest --cov=app --cov-report=term-missing -q
```

### Test Categories

| Module | What it Tests |
|---|---|
| `test_sql_safety.py` | Safety validator: blocked keywords, dynamic SQL, multi-statement, comments |
| `test_sql_normalizer.py` | SQL normalisation and canonicalisation |
| `test_table_extractor.py` | Table name extraction from SQL strings |
| `test_cache_lookup.py` | Semantic cache hit/miss logic with in-memory Qdrant |
| `test_result_store.py` | Parquet/JSON result storage and retrieval |
| `test_api_contract.py` | FastAPI endpoint contracts, request validation (422s), health structure |

> The test suite uses the in-memory Qdrant fallback. End-to-end verification (schema indexing, `/query` cache miss/hit, `/cache/invalidate`, `/cache/purge`, `/cache/stats`) has been validated against a real local Qdrant persistence store.

---

## 🔄 CI/CD

> **Note:** A GitHub Actions workflow is not yet included in the repository. The following is the recommended configuration for `.github/workflows/ci.yml`.

```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Cache pip dependencies
        uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-pip-${{ hashFiles('requirements.txt') }}

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run tests
        env:
          SQLSERVER_MOCK_MODE: "true"
        run: pytest -q

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          token: ${{ secrets.CODECOV_TOKEN }}
```

---

## 📊 Performance

### Latency Profile (Mock Mode, Local Machine)

| Operation | Typical Latency |
|---|---|
| Health check (`GET /health`) | < 5 ms |
| Cache hit (`POST /query`) | 20 – 80 ms |
| Cache miss — LLM + DB (`POST /query`) | 1 – 4 s (LLM-bound) |
| Schema reindex (`POST /schema/reindex`) | 2 – 10 s (embedding-bound) |
| Cache invalidation | < 50 ms |

### Throughput Notes

- Cache hits are I/O-bound (Qdrant vector search + file read) and scale well horizontally.
- Cache misses are LLM-bound; throughput depends on Azure OpenAI quota and token limits.
- The local embedding model (`all-MiniLM-L6-v2`) runs on CPU with ~5–20 ms per sentence.

### Scalability Recommendations

| Concern | Recommendation |
|---|---|
| High concurrency | Run multiple Uvicorn workers: `--workers 4` |
| Large result sets | Move `ResultStore` to object storage (S3 / Azure Blob) |
| Schema changes | Use CDC-triggered `POST /schema/reindex` webhooks |
| Multi-tenant | Add `tenant_id` filter to schema and cache vector searches |
| LLM cost reduction | Lower `SQL_CACHE_THRESHOLD` to `0.95` to increase cache hit rate |

---

## 🔒 Security

### SQL Injection Prevention

SQLRouter's validator (`app/sql/safety.py`) enforces a strict allowlist:

```
Blocked:  INSERT, UPDATE, DELETE, MERGE, DROP, ALTER, CREATE, TRUNCATE
Blocked:  EXEC, EXECUTE, GRANT, REVOKE
Blocked:  xp_* (extended procedures), sp_* (stored procedures)
Blocked:  DECLARE, SET @variable (dynamic SQL)
Blocked:  -- and /* */ (comments)
Blocked:  ; before the final character (multi-statement)
Allowed:  SELECT ... and WITH ... (CTEs) only
```

### Production Hardening Checklist

- [ ] **Authentication:** Add API key or OAuth2 middleware before exposing publicly
- [ ] **Rate Limiting:** Limit `/query` endpoint to prevent LLM cost abuse
- [ ] **Secrets Management:** Never commit `.env` to source control; use a secrets manager (Azure Key Vault, AWS Secrets Manager)
- [ ] **TLS:** Run behind a reverse proxy (Nginx/Caddy) with TLS termination
- [ ] **Network Isolation:** Deploy in a VNet/VPC with no public SQL Server exposure
- [ ] **Result File Security:** Restrict `storage/results/` access to the service account only
- [ ] **Qdrant Auth:** Enable Qdrant API key auth if using a remote Qdrant cluster
- [ ] **Input Length Limits:** Add a maximum character limit on the `question` field
- [ ] **Audit Logging:** Log all executed SQL queries with user/thread context

---

## 📝 Logging & Monitoring

### Log Format

SQLRouter uses Python's standard `logging` module. Set `LOG_LEVEL` in `.env` to control verbosity.

```bash
LOG_LEVEL=DEBUG   # Show all internal pipeline steps
LOG_LEVEL=INFO    # Default — shows queries, cache hits, errors
LOG_LEVEL=WARNING # Quiet mode
```

### Key Log Events

| Event | Level | Description |
|---|---|---|
| Service startup | INFO | App name, env, host, port |
| Schema reindex | INFO | Number of chunks indexed |
| Query received | INFO | Thread ID + question |
| Cache hit/miss | INFO | Score, cache ID |
| SQL executed | INFO | Row count, execution time |
| SQL rejected | WARNING | Reason for safety rejection |
| LLM error | ERROR | Provider error details |
| Qdrant error | ERROR | Connection or point ID issues |

### Production Observability (Recommended)

```python
# Add OpenTelemetry instrumentation to app/main.py
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
FastAPIInstrumentor.instrument_app(app)
```

Ship structured JSON logs to your preferred aggregator (Datadog, Elastic, Loki, CloudWatch).

---

## ❓ FAQ

<details>
<summary><strong>Does SQLRouter work without Azure OpenAI?</strong></summary>

Yes. Set `SQLSERVER_MOCK_MODE=true` and leave Azure OpenAI credentials empty. The system will use its rule-based fallback for SQL generation. Results will be less accurate than GPT-4o but the full pipeline (cache, safety, schema retrieval) still operates.

</details>

<details>
<summary><strong>Can I use OpenAI directly instead of Azure OpenAI?</strong></summary>

Not out of the box — the current `LLM_PROVIDER` only supports `azure_openai`. You can add a new provider by implementing the base LLM abstraction in `app/llm/` and registering it in `app/llm/factory.py`.

</details>

<details>
<summary><strong>Does it work with databases other than SQL Server?</strong></summary>

The safety validator and NOLOCK injector are SQL Server-specific. The embedding, caching, and LLM layers are database-agnostic. Support for PostgreSQL or MySQL could be added by replacing `app/db/sqlserver.py` and disabling the NOLOCK node.

</details>

<details>
<summary><strong>What happens when Qdrant is unavailable?</strong></summary>

The `QdrantVectorStore` falls back to an in-memory store when the local path is not accessible. This means schema and cache data will not persist across restarts, but the service remains functional.

</details>

<details>
<summary><strong>How do I tune the cache threshold?</strong></summary>

Lower `SQL_CACHE_THRESHOLD` (e.g., `0.95`) for a higher cache hit rate at the cost of slightly less precise matches. Raise it (e.g., `0.99`) for stricter matching. Tune based on production hit/miss traces and result quality feedback.

</details>

<details>
<summary><strong>How do I add a new database view to the schema?</strong></summary>

Add the view definition to the schema reader (`app/db/schema_reader.py`) or provide it through the SQL Server introspection logic, then call `POST /schema/reindex` to re-embed and store the new chunks in Qdrant.

</details>

<details>
<summary><strong>Are query results stored permanently?</strong></summary>

Result files (Parquet/JSON) are stored in `storage/results/` until purged. Cache entries in Qdrant store only the file path (`result_pointer`). You can purge stale entries with `POST /cache/purge`, but result files are not automatically deleted — implement a cleanup job for production use.

</details>

---

## 🛠️ Troubleshooting

| Symptom | Resolution |
|---|---|
| `ODBC Driver not found` | Install [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) |
| SQL Server connection refused | Verify `SQLSERVER_HOST`, `SQLSERVER_PORT`, credentials, and `SQLSERVER_TRUST_CERT` / `SQLSERVER_ENCRYPT` flags |
| Qdrant storage error | Ensure `storage/qdrant/` directory exists and is writable by the process user |
| Embedding model download failure | Set the HuggingFace `local_files_only=False` flag; or pre-download the model and set `TRANSFORMERS_OFFLINE=1` |
| Azure OpenAI 401 / 404 | Verify `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_NAME`, and `AZURE_OPENAI_API_VERSION` |
| Cache false positives (wrong results) | Raise `SQL_CACHE_THRESHOLD` (e.g., `0.99`) |
| Cache always misses | Verify schema is indexed; check Qdrant collection names match env vars |
| `Point id ... is not a valid UUID` | Real Qdrant requires UUID or unsigned int IDs — IDs are generated via `app/utils/ids.py::new_point_id`. Verify `qdrant-client >= 1.10` |
| `QdrantClient has no attribute 'search'` | Upgrade: `pip install 'qdrant-client>=1.10'` — the `search()` method was removed in favour of `query_points()` |
| `422 Unprocessable Entity` on `/query` | The `question` field is required; ensure your request body includes it |
| Slow first query | The embedding model downloads on first use (~90 MB). Subsequent calls are fast |
| High memory usage | The sentence-transformer model loads into RAM. Use a machine with ≥ 2 GB RAM |

---

## 🗺️ Roadmap

| Version | Feature | Status |
|---|---|---|
| 0.1.0 | Core pipeline, FastAPI, Qdrant cache, SQL safety | ✅ Released |
| 0.2.0 | Docker Compose + GitHub Actions CI workflow | 🔄 Planned |
| 0.2.0 | OpenTelemetry traces + metrics | 🔄 Planned |
| 0.3.0 | Multi-tenant support (`tenant_id` filter) | 🔄 Planned |
| 0.3.0 | OpenAI (non-Azure) provider support | 🔄 Planned |
| 0.4.0 | PostgreSQL + MySQL database adapters | 🔄 Planned |
| 0.4.0 | Result file lifecycle management (TTL + cleanup) | 🔄 Planned |
| 0.5.0 | Web UI for query exploration | 💡 Idea |
| 0.5.0 | CDC-triggered cache invalidation webhooks | 💡 Idea |
| 1.0.0 | GA release with full test coverage + docs site | 💡 Idea |

---

## 📜 Changelog

### [0.1.0] — Initial Release

**Added:**
- FastAPI service with `/query`, `/health`, `/cache/*`, `/schema/reindex` endpoints
- LangGraph-style modular agent pipeline (classify → schema → generate → validate → cache → execute → summarise → respond)
- Qdrant-backed dual-vector semantic cache (NL + SQL vectors, 0.97 threshold)
- Local in-memory Qdrant fallback for development and CI
- SQL safety validator blocking all non-SELECT patterns
- `WITH (NOLOCK)` automatic injection
- SQL normalisation and table dependency extraction
- Sentence-Transformers local embedding with hash-based fallback
- Azure OpenAI GPT-4o integration for SQL generation and result summarisation
- Parquet (primary) + JSON (fallback) result storage
- Table-based cache invalidation and bulk purge
- Business rules YAML configuration
- Standalone schema indexer script
- 30-test pytest suite

---

## 🤝 Contributing

Contributions are welcome. Please follow these steps:

1. **Fork** the repository and create a feature branch: `git checkout -b feature/my-feature`
2. **Install** dependencies: `pip install -r requirements.txt`
3. **Make your changes** with tests for new functionality
4. **Run the test suite:** `pytest -q` — all 30 tests must pass
5. **Commit** with a descriptive message following [Conventional Commits](https://www.conventionalcommits.org/): `feat: add PostgreSQL adapter`
6. **Open a Pull Request** against `main` with a clear description of the change

### Code Style Guidelines

- Follow [PEP 8](https://peps.python.org/pep-0008/) and type-annotate all functions
- Use [Black](https://github.com/psf/black) for formatting: `black app/ tests/`
- Use [isort](https://pycli.readthedocs.io/projects/isort/) for import sorting
- Keep modules focused — one responsibility per file
- Write docstrings for public functions and classes
- Add or update tests for every behaviour change

### Reporting Issues

Please open a [GitHub Issue](https://github.com/inamdarmihir/sqlrouter/issues) with:
- SQLRouter version
- Python version
- Minimal reproduction steps
- Full error traceback

---

## 📄 License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for the full text.

---

## 🙏 Acknowledgements

SQLRouter is built on the shoulders of these excellent open-source projects:

- [FastAPI](https://fastapi.tiangolo.com/) — the modern, fast web framework for building APIs with Python
- [LangGraph](https://github.com/langchain-ai/langgraph) — stateful, multi-actor agent orchestration
- [LangChain](https://python.langchain.com/) — the composable LLM framework
- [Qdrant](https://qdrant.tech/) — high-performance vector database with local persistence
- [sentence-transformers](https://www.sbert.net/) — state-of-the-art sentence embeddings
- [SQLGlot](https://github.com/tobymao/sqlglot) — SQL dialect-aware parser and transpiler
- [Pydantic](https://docs.pydantic.dev/) — data validation using Python type hints
- [Pandas](https://pandas.pydata.org/) + [PyArrow](https://arrow.apache.org/docs/python/) — high-performance data manipulation and Parquet I/O

---

## 👥 Maintainers & Community

| Role | GitHub |
|---|---|
| Author & Maintainer | [@inamdarmihir](https://github.com/inamdarmihir) |

### Links

- 📦 **Repository:** [github.com/inamdarmihir/sqlrouter](https://github.com/inamdarmihir/sqlrouter)
- 🐛 **Issues:** [github.com/inamdarmihir/sqlrouter/issues](https://github.com/inamdarmihir/sqlrouter/issues)
- 💬 **Discussions:** [github.com/inamdarmihir/sqlrouter/discussions](https://github.com/inamdarmihir/sqlrouter/discussions)

---

<div align="center">

Made with ❤️ by [@inamdarmihir](https://github.com/inamdarmihir)

*If SQLRouter saves you time, please consider giving the repository a ⭐*

</div>
