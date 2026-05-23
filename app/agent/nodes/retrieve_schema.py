from app.agent.state import AgentState
from app.config import get_settings
from app.embeddings.local import LocalEmbeddingService
from app.vector.schema_store import SchemaStore


def retrieve_schema_context(state: AgentState, schema_store: SchemaStore) -> AgentState:
    settings = get_settings()
    emb = LocalEmbeddingService()
    qvec = emb.embed_text(state.get('user_query', ''))
    state['schema_context'] = schema_store.search(qvec, top_k=settings.schema_top_k)
    return state
