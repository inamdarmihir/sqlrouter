from app.agent.nodes.cache_lookup import semantic_cache_lookup


class DummyVector:
    def __init__(self, candidates):
        self.candidates = candidates
        self.updated = []

    def search(self, collection, vector, limit, filters=None, vector_name=None):
        return self.candidates.get(vector_name, [])

    def update_payload(self, collection, point_id, payload):
        self.updated.append((point_id, payload))


class DummyCacheStore:
    collection = 'query_cache'

    def __init__(self, candidates):
        self.candidates = candidates
        self.vector_store = DummyVector(candidates)

    def search_cache(self, query_nl_vec, query_sql_vec, top_k=10):
        return self.candidates



def build_state():
    return {
        'user_query': 'sales query',
        'normalized_sql': 'select * from t',
        'table_dependencies': ['db.schema.table1'],
        'errors': [],
    }


def test_stale_is_miss(monkeypatch):
    candidates = [{'id': '1', 'score': 0.99, 'payload': {'stale': True, 'query_type': 'sql', 'table_dependencies': ['db.schema.table1']}}]
    store = DummyCacheStore(candidates)
    state = semantic_cache_lookup(build_state(), store)
    assert state['cache_hit'] is False


def test_low_score_is_miss(monkeypatch):
    candidates = []
    store = DummyCacheStore(candidates)
    state = semantic_cache_lookup(build_state(), store)
    assert state['cache_hit'] is False


def test_different_table_dependency_is_miss(monkeypatch):
    candidates = [{'id': '1', 'score': 0.99, 'payload': {'stale': False, 'query_type': 'sql', 'table_dependencies': ['other.table']}}]
    store = DummyCacheStore(candidates)
    state = semantic_cache_lookup(build_state(), store)
    assert state['cache_hit'] is False


def test_valid_high_score_same_table_is_hit(monkeypatch):
    candidates = [{'id': '1', 'score': 0.99, 'payload': {'stale': False, 'query_type': 'sql', 'table_dependencies': ['db.schema.table1'], 'result_pointer': './x.json', 'hit_count': 0}}]
    store = DummyCacheStore(candidates)
    state = semantic_cache_lookup(build_state(), store)
    assert state['cache_hit'] is True
    assert state['cache_id'] == '1'
