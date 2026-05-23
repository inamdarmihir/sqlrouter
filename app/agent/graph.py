from pathlib import Path
import yaml

from app.agent.nodes.cache_lookup import semantic_cache_lookup
from app.agent.nodes.cache_write import cache_write
from app.agent.nodes.classify import classify_intent
from app.agent.nodes.execute_sql import execute_sql
from app.agent.nodes.final_response import final_response
from app.agent.nodes.generate_sql import generate_sql
from app.agent.nodes.retrieve_schema import retrieve_schema_context
from app.agent.nodes.summarize import summarize_result
from app.agent.nodes.validate_sql import validate_sql
from app.agent.state import AgentState
from app.cache.result_store import ResultStore
from app.db.sqlserver import SQLServerClient
from app.embeddings.local import LocalEmbeddingService
from app.llm.factory import get_llm_service
from app.utils.ids import new_id
from app.vector.collections import ensure_default_collections
from app.vector.qdrant_client import QdrantVectorStore
from app.vector.query_cache_store import QueryCacheStore
from app.vector.schema_store import SchemaStore


class T2SQLGraph:
    def __init__(self) -> None:
        self.vector = QdrantVectorStore()
        ensure_default_collections(self.vector)
        self.schema_store = SchemaStore(self.vector)
        self.cache_store = QueryCacheStore(self.vector)
        self.sql_client = SQLServerClient()
        self.result_store = ResultStore()
        self.llm = get_llm_service()
        self.embedding = LocalEmbeddingService()
        rules_path = Path('config/business_rules.yaml')
        if rules_path.exists():
            self.business_rules = [r['text'] for r in yaml.safe_load(rules_path.read_text()).get('business_rules', [])]
        else:
            self.business_rules = []

    def run(self, question: str, thread_id: str | None = None) -> dict:
        state: AgentState = {
            'thread_id': thread_id or new_id('thread'),
            'user_query': question,
            'errors': [],
            'cache_hit': False,
            'columns': [],
            'table_dependencies': [],
            'schema_context': [],
        }
        state = classify_intent(state)
        if state.get('intent') != 'analytics':
            state.setdefault('errors', []).append('Only analytics style queries are supported')
            return final_response(state)['final_answer']
        state = retrieve_schema_context(state, self.schema_store)
        state = generate_sql(state, self.llm, self.business_rules)
        state = validate_sql(state)
        state = semantic_cache_lookup(state, self.cache_store)
        state = execute_sql(state, self.sql_client, self.result_store)
        state = summarize_result(state, self.llm)
        state = cache_write(state, self.cache_store, self.result_store)
        state = final_response(state)
        return state['final_answer']

_graph_instance: T2SQLGraph | None = None


def get_graph() -> T2SQLGraph:
    """Return the module-level singleton T2SQLGraph, creating it on first call."""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = T2SQLGraph()
    return _graph_instance
