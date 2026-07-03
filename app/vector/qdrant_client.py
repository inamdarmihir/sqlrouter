import math
from collections import defaultdict
from typing import Any

from app.config import get_settings
from app.vector.base import BaseVectorStore


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class InMemoryVectorStore(BaseVectorStore):
    def __init__(self) -> None:
        self._collections: dict[str, list[dict[str, Any]]] = defaultdict(list)

    def ensure_collection(self, name: str, vector_size: int, named_vectors: dict[str, int] | None = None) -> None:
        self._collections.setdefault(name, [])

    def upsert(self, collection: str, points: list[dict[str, Any]]) -> None:
        existing = {p['id']: p for p in self._collections[collection]}
        for point in points:
            existing[point['id']] = point
        self._collections[collection] = list(existing.values())

    def _match(self, payload: dict[str, Any], filters: dict[str, Any] | None) -> bool:
        if not filters:
            return True
        for key, val in filters.items():
            current = payload.get(key)
            if isinstance(current, list) and not isinstance(val, list):
                if val not in current:
                    return False
            elif current != val:
                return False
        return True

    def search(self, collection: str, vector: list[float], limit: int, filters: dict[str, Any] | None = None, vector_name: str | None = None) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for point in self._collections.get(collection, []):
            if not self._match(point.get('payload', {}), filters):
                continue
            vec = point.get('vector', {})[vector_name] if vector_name and isinstance(point.get('vector'), dict) else point.get('vector', [])
            score = _cosine(vector, vec)
            results.append({'id': point['id'], 'score': score, 'payload': point.get('payload', {})})
        return sorted(results, key=lambda x: x['score'], reverse=True)[:limit]

    def scroll(self, collection: str, filters: dict[str, Any] | None = None, limit: int = 100) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for point in self._collections.get(collection, []):
            if self._match(point.get('payload', {}), filters):
                out.append({'id': point['id'], 'payload': point.get('payload', {}), 'vector': point.get('vector')})
        return out[:limit]

    def update_payload(self, collection: str, point_id: str, payload: dict[str, Any]) -> None:
        for point in self._collections.get(collection, []):
            if point['id'] == point_id:
                point['payload'] = {**point.get('payload', {}), **payload}
                break

    def delete(self, collection: str, point_ids: list[str]) -> int:
        before = len(self._collections.get(collection, []))
        self._collections[collection] = [p for p in self._collections.get(collection, []) if p['id'] not in set(point_ids)]
        return before - len(self._collections.get(collection, []))


class QdrantVectorStore(BaseVectorStore):
    def __init__(self) -> None:
        settings = get_settings()
        self._fallback = InMemoryVectorStore()
        self._client = None
        try:
            from qdrant_client import QdrantClient
            self._client = QdrantClient(path=settings.qdrant_local_path)
        except Exception:
            self._client = None

    def ensure_collection(self, name: str, vector_size: int, named_vectors: dict[str, int] | None = None) -> None:
        if self._client is None:
            self._fallback.ensure_collection(name, vector_size, named_vectors)
            return
        from qdrant_client.http import models
        collections = {c.name for c in self._client.get_collections().collections}
        if name in collections:
            return
        if named_vectors:
            vectors = {k: models.VectorParams(size=v, distance=models.Distance.COSINE) for k, v in named_vectors.items()}
            self._client.create_collection(collection_name=name, vectors_config=vectors)
        else:
            self._client.create_collection(
                collection_name=name,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            )

    def upsert(self, collection: str, points: list[dict[str, Any]]) -> None:
        if self._client is None:
            self._fallback.upsert(collection, points)
            return
        from qdrant_client.http import models
        qpoints = [
            models.PointStruct(id=p['id'], vector=p['vector'], payload=p.get('payload', {}))
            for p in points
        ]
        self._client.upsert(collection_name=collection, points=qpoints)

    def search(self, collection: str, vector: list[float], limit: int, filters: dict[str, Any] | None = None, vector_name: str | None = None) -> list[dict[str, Any]]:
        if self._client is None:
            return self._fallback.search(collection, vector, limit, filters, vector_name)
        from qdrant_client.http import models
        qfilter = None
        if filters:
            qfilter = models.Filter(must=[models.FieldCondition(key=k, match=models.MatchValue(value=v)) for k, v in filters.items()])
        query_kwargs: dict[str, Any] = {}
        if vector_name:
            query_kwargs['using'] = vector_name
        response = self._client.query_points(
            collection_name=collection,
            query=vector,
            limit=limit,
            query_filter=qfilter,
            **query_kwargs,
        )
        return [{'id': str(r.id), 'score': float(r.score), 'payload': r.payload or {}} for r in response.points]

    def scroll(self, collection: str, filters: dict[str, Any] | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if self._client is None:
            return self._fallback.scroll(collection, filters, limit)
        from qdrant_client.http import models
        qfilter = None
        if filters:
            qfilter = models.Filter(must=[models.FieldCondition(key=k, match=models.MatchValue(value=v)) for k, v in filters.items()])
        points, _ = self._client.scroll(collection_name=collection, limit=limit, scroll_filter=qfilter)
        return [{'id': str(p.id), 'payload': p.payload or {}, 'vector': p.vector} for p in points]

    def update_payload(self, collection: str, point_id: str, payload: dict[str, Any]) -> None:
        if self._client is None:
            self._fallback.update_payload(collection, point_id, payload)
            return
        self._client.set_payload(collection_name=collection, payload=payload, points=[point_id])

    def delete(self, collection: str, point_ids: list[str]) -> int:
        if self._client is None:
            return self._fallback.delete(collection, point_ids)
        self._client.delete(collection_name=collection, points_selector=point_ids)
        return len(point_ids)
