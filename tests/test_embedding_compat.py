import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from tests import test_home_settings as fixtures
from backend.app.characters import actors
from backend.app.memory import retrieval


class EmbeddingCompatibilityTests(unittest.TestCase):
    setUp = fixtures.HomeSettingsTests.setUp
    tearDown = fixtures.HomeSettingsTests.tearDown

    def test_bailian_v3_batches_stay_within_ten_inputs(self):
        cfg = {'api_key': 'fake', 'embedding_model': 'text-embedding-v3',
               'base_url': 'https://embedding.invalid/v1'}
        client = MagicMock()
        client.__enter__.return_value = client
        def embed(**kwargs):
            self.assertLessEqual(len(kwargs['input']), 10)
            return SimpleNamespace(data=[SimpleNamespace(embedding=[1., 0.]) for _ in kwargs['input']],
                                   usage=SimpleNamespace(prompt_tokens=1, total_tokens=1))
        client.embeddings.create.side_effect = embed
        with actors.role_scope('owner', 'default', 'wan'), patch('openai.OpenAI', return_value=client):
            retrieval.build_index([{'text': f'资料{i}'} for i in range(12)], cfg)

    def test_v3_accepts_calibrated_similarity_and_honors_override(self):
        records = [{'text': '用户的历史偏好'}]
        cfg = {'embedding_model': 'text-embedding-v3', 'api_key': 'fake'}
        index = MagicMock()
        index.as_retriever.return_value.retrieve.return_value = [
            SimpleNamespace(score=.60, node=SimpleNamespace(metadata={'candidate': 0}))]
        with actors.role_scope('owner', 'default', 'wan'):
            key = retrieval.index_key(records, cfg)
            entry = retrieval.IndexEntry(index, key, ())
            with patch.object(retrieval, 'prepare_index', return_value=entry):
                result = retrieval.hybrid_rank('换种说法询问偏好', records, [], cfg)
                self.assertTrue(result)
                result = retrieval.hybrid_rank('换种说法询问偏好', records, [],
                    {**cfg, 'embedding_min_similarity': .65})
                self.assertFalse(result)
