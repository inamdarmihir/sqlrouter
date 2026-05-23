from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = Field(default='local-t2sql-qdrant-edge', alias='APP_NAME')
    app_env: str = Field(default='local', alias='APP_ENV')
    api_host: str = Field(default='0.0.0.0', alias='API_HOST')
    api_port: int = Field(default=8000, alias='API_PORT')
    log_level: str = Field(default='INFO', alias='LOG_LEVEL')

    sqlserver_host: str = Field(default='localhost', alias='SQLSERVER_HOST')
    sqlserver_port: int = Field(default=1433, alias='SQLSERVER_PORT')
    sqlserver_database: str = Field(default='COPA_REV_ACC', alias='SQLSERVER_DATABASE')
    sqlserver_user: str = Field(default='', alias='SQLSERVER_USER')
    sqlserver_password: str = Field(default='', alias='SQLSERVER_PASSWORD')
    sqlserver_driver: str = Field(default='ODBC Driver 18 for SQL Server', alias='SQLSERVER_DRIVER')
    sqlserver_trust_cert: str = Field(default='yes', alias='SQLSERVER_TRUST_CERT')
    sqlserver_encrypt: str = Field(default='no', alias='SQLSERVER_ENCRYPT')
    sqlserver_timeout: int = Field(default=60, alias='SQLSERVER_TIMEOUT')
    sqlserver_mock_mode: bool = Field(default=True, alias='SQLSERVER_MOCK_MODE')

    qdrant_mode: str = Field(default='local', alias='QDRANT_MODE')
    qdrant_local_path: str = Field(default='./storage/qdrant', alias='QDRANT_LOCAL_PATH')
    qdrant_collection_schema: str = Field(default='schema_chunks', alias='QDRANT_COLLECTION_SCHEMA')
    qdrant_collection_cache: str = Field(default='query_cache', alias='QDRANT_COLLECTION_CACHE')

    embedding_model: str = Field(default='sentence-transformers/all-MiniLM-L6-v2', alias='EMBEDDING_MODEL')
    embedding_dim: int = Field(default=384, alias='EMBEDDING_DIM')

    llm_provider: str = Field(default='azure_openai', alias='LLM_PROVIDER')
    azure_openai_endpoint: str = Field(default='', alias='AZURE_OPENAI_ENDPOINT')
    azure_openai_api_key: str = Field(default='', alias='AZURE_OPENAI_API_KEY')
    azure_openai_deployment_name: str = Field(default='', alias='AZURE_OPENAI_DEPLOYMENT_NAME')
    azure_openai_api_version: str = Field(default='2024-08-01-preview', alias='AZURE_OPENAI_API_VERSION')

    max_result_rows: int = Field(default=500, alias='MAX_RESULT_ROWS')
    result_preview_rows: int = Field(default=20, alias='RESULT_PREVIEW_ROWS')
    sql_cache_threshold: float = Field(default=0.97, alias='SQL_CACHE_THRESHOLD')
    schema_top_k: int = Field(default=12, alias='SCHEMA_TOP_K')


@lru_cache
def get_settings() -> Settings:
    return Settings()
