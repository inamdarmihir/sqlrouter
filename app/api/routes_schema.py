from pathlib import Path
import yaml

from fastapi import APIRouter

from app.db.schema_reader import SchemaReader
from app.embeddings.local import LocalEmbeddingService
from app.utils.ids import new_point_id
from app.utils.time import now_ts
from app.vector.schema_store import SchemaStore
from app.vector.collections import ensure_default_collections
from app.vector.qdrant_client import QdrantVectorStore

router = APIRouter(tags=['schema'])


def _run_reindex() -> int:
    vector = QdrantVectorStore()
    ensure_default_collections(vector)
    schema_store = SchemaStore(vector)
    reader = SchemaReader()
    embedder = LocalEmbeddingService()
    chunks = reader.read_schema_chunks()

    rules_path = Path('config/business_rules.yaml')
    if rules_path.exists():
        rules = yaml.safe_load(rules_path.read_text()).get('business_rules', [])
        for rule in rules:
            chunks.append({
                'object_type': 'business_rule',
                'database_name': '',
                'schema_name': '',
                'table_name': '',
                'column_name': '',
                'text': rule['text'],
                'tags': [rule['name']],
            })

    texts = [c['text'] for c in chunks]
    vectors = embedder.embed_batch(texts)
    points = []
    for c, v in zip(chunks, vectors):
        points.append({
            'id': new_point_id(),
            'vector': v,
            'payload': {**c, 'last_indexed_at': now_ts()},
        })
    schema_store.upsert_chunks(points)
    return len(points)


@router.post('/schema/reindex')
def schema_reindex() -> dict:
    count = _run_reindex()
    return {'indexed_count': count}
