"""Exact pgvector search over a caller-authorized set of cached text nodes."""
import hashlib
import json
import math
from types import SimpleNamespace

from sqlalchemy import text
from backend.app.infrastructure import storage


def cache_identity(user, cfg, content):
    fingerprint = hashlib.sha256((str(cfg.get('base_url', '')) + ':' + cfg['embedding_model']).encode()).hexdigest()
    return hashlib.sha256((user + ':' + fingerprint + ':' + content).encode()).hexdigest()


def vector_literal(vector):
    values = [float(value) for value in vector]
    if not values or not all(math.isfinite(value) for value in values):
        raise ValueError('Invalid embedding vector')
    return json.dumps(values, separators=(',', ':'), allow_nan=False)


class PostgresIndex:
    def __init__(self, nodes, embed_model, cfg):
        self.engine = storage.get_store().engine
        self.user = storage.scope.get()[0]
        self.embed_model = embed_model
        self.cfg = cfg
        self.nodes = {}
        self.insert_nodes(nodes)

    def insert_nodes(self, nodes):
        contents = [node.text for node in nodes]
        vectors = self.embed_model.get_text_embedding_batch(contents)
        if len(vectors) != len(nodes):
            raise ValueError('Embedding batch size mismatch')
        updates = [{'id': cache_identity(self.user, self.cfg, content), 'user': self.user,
                    'vector': vector_literal(vector)} for content, vector in zip(contents, vectors)]
        if updates:
            with self.engine.begin() as connection:
                connection.execute(text('UPDATE chat_memory_embeddings '
                    'SET embedding = CAST(:vector AS vector) WHERE id = :id AND user_id = :user'), updates)
        for node, update in zip(nodes, updates):
            self.nodes.setdefault(update['id'], []).append(node)

    def as_retriever(self, similarity_top_k=12):
        return SimpleNamespace(retrieve=lambda query: self.retrieve(query, similarity_top_k))

    def retrieve(self, query, limit):
        vector = self.embed_model.get_query_embedding(query)
        literal = vector_literal(vector)
        if not self.nodes:
            return []
        # Exact search keeps authorization and dimension filters within the
        # distance query, without ANN post-filter recall loss.
        statement = text('SELECT id, 1 - (embedding <=> CAST(:query AS vector)) AS score '
                         'FROM chat_memory_embeddings WHERE user_id = :user AND id = ANY(:ids) '
                         'AND vector_dims(embedding) = :dimensions '
                         'ORDER BY embedding <=> CAST(:query AS vector) LIMIT :limit')
        with self.engine.connect() as connection:
            rows = connection.execute(statement, {'query': literal, 'user': self.user,
                'ids': list(self.nodes), 'dimensions': len(vector), 'limit': limit}).mappings().all()
        return [SimpleNamespace(node=node, score=row['score']) for row in rows
                for node in self.nodes[row['id']] if row['score'] is not None]
