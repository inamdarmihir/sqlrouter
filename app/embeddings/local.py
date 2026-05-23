import hashlib
from typing import Optional

from app.config import get_settings
from app.embeddings.base import BaseEmbeddingService


class LocalEmbeddingService(BaseEmbeddingService):
    def __init__(self) -> None:
        self._settings = get_settings()
        self._model: Optional[object] = None
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self._settings.embedding_model, local_files_only=True)
        except Exception:
            self._model = None

    def _hash_embed(self, text: str) -> list[float]:
        dim = self._settings.embedding_dim
        vec = [0.0] * dim
        digest = hashlib.sha256(text.encode('utf-8')).digest()
        for i, b in enumerate(digest):
            vec[i % dim] += b / 255.0
        return vec

    def embed_text(self, text: str) -> list[float]:
        if self._model is None:
            return self._hash_embed(text)
        return list(self._model.encode([text], normalize_embeddings=True)[0])

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if self._model is None:
            return [self._hash_embed(t) for t in texts]
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return [list(v) for v in vectors]
