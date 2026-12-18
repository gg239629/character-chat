import unittest

from scripts.benchmark_memory_recall import run_case
from tests import test_home_settings as fixtures
from backend.app.memory import retrieval
from unittest.mock import patch


class MemoryRecallRegressionTests(unittest.TestCase):
    setUp = fixtures.HomeSettingsTests.setUp
    tearDown = fixtures.HomeSettingsTests.tearDown

    def test_recent_raw_beats_other_locations_important_facts(self):
        with patch.object(retrieval, 'embedding_config', return_value=None):
            result = run_case(self.store, 'recent', 0, 9)
        self.assertTrue(result['complete'], result)

    def test_raw_beyond_recent_window_is_searchable(self):
        with patch.object(retrieval, 'embedding_config', return_value=None):
            result = run_case(self.store, 'remote_raw', 0, 9)
        self.assertTrue(result['complete'], result)

    def test_identifier_followup_recovers_both_evidence_records(self):
        with patch.object(retrieval, 'embedding_config', return_value=None):
            result = run_case(self.store, 'multihop', 0, 9)
        self.assertTrue(result['complete'], result)

    def test_other_role_private_memory_stays_excluded(self):
        with patch.object(retrieval, 'embedding_config', return_value=None):
            result = run_case(self.store, 'permission', 0, 9)
        self.assertFalse(result['forbidden_returned'], result)

    def test_factual_questions_can_trigger_historical_recall(self):
        from backend.app.characters.context_budget import needs_recall
        for question in ('我的生日是哪天？', '点拿铁时应该怎样调整甜度？', '我家宠物叫什么？'):
            self.assertTrue(needs_recall(question), question)

    def test_long_original_can_return_a_matching_tail_excerpt(self):
        from sqlalchemy.orm import Session
        from backend.app.characters import actors
        from backend.app.conversations import chat_history
        from backend.app.memory import role_memory
        with Session(self.store.engine) as db:
            db.add(chat_history.Message(id='long-original', conversation_id='default', role='user',
                content='设备维护记录。' * 500 + '植物园团建预约编号是 Q7M9。', speaker='', created_at=1))
            db.commit()
        with actors.role_scope('owner', 'default', 'wan'), patch.object(retrieval, 'embedding_config', return_value=None):
            result = role_memory.remember('owner', 'default', 'wan', '植物园团建预约编号是什么？', False,
                budget=3000, recall_budget=1200)
        self.assertTrue(any(event['id'] == 'long-original' and 'Q7M9' in event['text']
                            for event in result['recall']), result)

    def test_identifier_followup_accepts_codes_adjacent_to_chinese(self):
        from backend.app.memory import role_memory
        base = {'channel': 'group', 'conversation_id': 'default', 'time': 1}
        records = [dict(base, id='topic', text='植物园团建采用活动代号W123'),
                   dict(base, id='date', text='活动代号W123改到十二月十八日')]
        result = role_memory._key_evidence('植物园团建最后日期', records, [], 1200,
                                           group=False, semantic=False)
        self.assertEqual({event['id'] for event in result}, {'topic', 'date'})

    def test_concurrent_cache_insert_preserves_other_batch_vectors(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        from sqlalchemy import select
        from sqlalchemy.orm import Session
        from backend.app.characters import actors
        from backend.app.memory.vector_index import cache_identity
        cfg = {'embedding_model': 'fake', 'api_key': 'fake', 'base_url': 'https://embedding.invalid'}
        client = MagicMock()
        client.__enter__.return_value = client
        def embed(**kwargs):
            # A competing worker fills one of the requested keys after our read.
            identity = cache_identity('owner', cfg, kwargs['input'][0])
            with Session(self.store.engine) as db:
                if not db.get(retrieval.Embedding, identity):
                    db.add(retrieval.Embedding(id=identity, user_id='owner', vector=[1., 0.], created_at=1))
                    db.commit()
            return SimpleNamespace(data=[SimpleNamespace(embedding=[1., 0.]) for _ in kwargs['input']],
                                   usage=SimpleNamespace(prompt_tokens=1, total_tokens=1))
        client.embeddings.create.side_effect = embed
        records = [{'text': '第一份资料'}, {'text': '第二份资料'}]
        with actors.role_scope('owner', 'default', 'wan'), patch('openai.OpenAI', return_value=client):
            retrieval.build_index(records, cfg)
        with Session(self.store.engine) as db:
            keys = set(db.scalars(select(retrieval.Embedding.id)))
        self.assertTrue({cache_identity('owner', cfg, record['text']) for record in records}.issubset(keys))


if __name__ == '__main__':
    unittest.main()
