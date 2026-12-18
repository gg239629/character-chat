import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from backend.app.memory.vector_index import PostgresIndex, cache_identity, vector_literal


class VectorIndexTests(unittest.TestCase):
    def test_cache_identity_separates_user_model_and_endpoint(self):
        cfg = {'embedding_model': 'one', 'base_url': 'https://embedding.invalid/v1'}
        identity = cache_identity('owner', cfg, 'same text')
        self.assertNotEqual(identity, cache_identity('other', cfg, 'same text'))
        self.assertNotEqual(identity, cache_identity('owner', {**cfg, 'embedding_model': 'two'}, 'same text'))
        self.assertNotEqual(identity, cache_identity('owner', {**cfg, 'base_url': 'https://other.invalid'}, 'same text'))

    def test_native_query_filters_authorized_ids_owner_and_dimensions(self):
        index = PostgresIndex.__new__(PostgresIndex)
        index.engine = MagicMock()
        index.user = 'owner'
        index.embed_model = MagicMock()
        index.embed_model.get_query_embedding.return_value = [1., 0.]
        node = SimpleNamespace(metadata={'candidate': 7})
        index.nodes = {'allowed-digest': [node]}
        connection = index.engine.connect.return_value.__enter__.return_value
        connection.execute.return_value.mappings.return_value.all.return_value = [
            {'id': 'allowed-digest', 'score': .95}]
        result = index.retrieve('query', 12)
        statement, params = connection.execute.call_args.args
        self.assertIn('user_id = :user AND id = ANY(:ids)', str(statement))
        self.assertIn('vector_dims(embedding) = :dimensions', str(statement))
        self.assertEqual(params['ids'], ['allowed-digest'])
        self.assertEqual(params['user'], 'owner')
        self.assertEqual(params['dimensions'], 2)
        self.assertIs(result[0].node, node)

    def test_invalid_embedding_is_rejected_before_sql(self):
        for value in ([], [float('nan')], [float('inf')]):
            with self.assertRaises(ValueError):
                vector_literal(value)


if __name__ == '__main__':
    unittest.main()
