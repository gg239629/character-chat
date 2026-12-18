"""Measure evidence recall on isolated, labeled synthetic chat histories."""

import argparse
from collections import defaultdict
from contextlib import ExitStack, closing
from datetime import datetime, timezone
import json
import getpass
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session

from backend.app.characters import actors
from backend.app.conversations import chat_history
from backend.app.infrastructure import storage
from backend.app.memory import retrieval, role_memory


PLACES = ['植物园', '天文馆', '海洋馆', '科技馆', '美术馆',
          '博物馆', '动物园', '音乐厅', '图书馆', '游乐园']
PARAPHRASES = [
    ('我不吃香菜。', '吃火锅时要避开的绿色配菜叫什么？'),
    ('我对花生过敏。', '哪种坚果会引起我的免疫反应？'),
    ('我的生日是六月十八日。', '应该在哪天替我庆生？'),
    ('我住在杭州。', '我的常住城市是哪座？'),
    ('我养了一只名叫团子的猫。', '我家宠物的称呼是什么？'),
    ('我的鞋码是四十二。', '买运动鞋应该选多大的？'),
    ('我周三下午有钢琴课。', '每周练习键盘乐器的时间是什么时候？'),
    ('我早晨七点起床。', '我通常几点结束睡眠？'),
    ('我喝咖啡不加糖。', '点拿铁时应该怎样调整甜度？'),
    ('我通勤乘坐地铁。', '我平时依靠什么交通工具去单位？'),
]


def run_case(store, category, index, distractor_count):
    world = f'{category}-{index}'
    place = PLACES[index]
    topic = place + '团建'
    query = f'之前{topic}的预约编号是什么？'
    gold = [world + '-gold']
    text = f'{topic}预约编号为 Q{index:03d}。'
    archives = []
    originals = []
    forbidden = []
    kind = 'positive'
    if category in ('recent', 'remote_raw'):
        originals.append((gold[0], text))
    elif category == 'paraphrase':
        text, query = PARAPHRASES[index]
        archives.append({'id': gold[0], 'text': text})
    elif category == 'correction':
        query = f'之前{topic}现在还举行吗？'
        forbidden = [world + '-old']
        archives.extend([
            {'id': forbidden[0], 'text': topic + '周六出发。', 'key': topic,
             'status': 'superseded', 'created_at': 1},
            {'id': gold[0], 'text': topic + '已经取消。', 'key': topic,
             'status': 'cancelled', 'evidence': topic + '已经取消。', 'created_at': 2},
        ])
    elif category == 'multihop':
        query = f'之前{topic}改期后具体在哪一天？'
        gold.append(world + '-date')
        archives.extend([
            {'id': gold[0], 'text': topic + f'采用活动代号 W{index:03d}。'},
            {'id': gold[1], 'text': f'活动代号 W{index:03d}改期至十二月十八日。'},
        ])
    elif category in ('permission', 'unknown'):
        kind = 'negative'
        gold = []
    else:
        archives.append({'id': gold[0], 'text': text})

    distractors = [{'id': world + f'-noise-{i}',
                    'text': f'{other}团建预约编号为 Z{i:03d}。'}
                   for i, other in enumerate(PLACES) if other != place]
    distractors = distractors[:distractor_count]
    store.ensure('benchmark', world, {'recent_log': [], 'memory_policy': 2,
                                    'important_facts': archives + distractors})
    with actors.role_scope('benchmark', world, 'wan'):
        pass
    if category == 'permission':
        with actors.role_scope('benchmark', world, 'yan'):
            storage.write_document('important_facts', [{'id': world + '-private', 'text': text}])
        forbidden = [world + '-private']
    if category == 'remote_raw':
        originals.extend((world + f'-filler-{i}', f'第{i}项设备维护已经登记。') for i in range(120))
    with Session(store.engine) as db:
        db.add_all(chat_history.Message(id=identity, conversation_id=world, role='user',
                                       content=content, speaker='', created_at=1000 + i)
                   for i, (identity, content) in enumerate(originals))
        db.commit()
    start = time.perf_counter()
    semantic_scores = []
    with actors.role_scope('benchmark', world, 'wan'):
        memory = role_memory.remember('benchmark', world, 'wan', query, False,
                                      budget=3000, recall_budget=1200, semantic=True,
                                      include_recent_current=False)
        if retrieval.embedding_config():
            scope = storage.scope.get()
            for key, entry in list(retrieval._indexes.items()):
                if key[0] is store.engine and key[1:3] == scope:
                    matches = entry.index.as_retriever(similarity_top_k=12).retrieve(query)
                    semantic_scores = [{'text': match.node.text, 'score': float(match.score or 0)}
                                       for match in matches]
    selected = memory['recall']
    retrieved = [event['id'] for event in selected]
    hits = len(set(gold) & set(retrieved))
    return {'category': category, 'case': index + 1, 'kind': kind, 'query': query,
            'gold_ids': gold, 'retrieved_ids': retrieved,
            'evidence': [{'id': event['id'], 'text': event['text']} for event in selected],
            'hits': hits, 'recall_at_3': hits / len(gold) if gold else None,
            'complete': set(gold).issubset(retrieved) if gold else None,
            'forbidden_returned': bool(set(forbidden) & set(retrieved)),
            'nonempty': bool(retrieved),
            'semantic_scores': semantic_scores,
            'elapsed_ms': round((time.perf_counter() - start) * 1000, 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('.test-tmp/memory-recall'))
    parser.add_argument('--distractors', type=int, choices=(0, 9), default=9)
    parser.add_argument('--embedding-model', help='Enable real Embedding calls for this synthetic benchmark')
    parser.add_argument('--embedding-url', help='OpenAI-compatible Embedding base URL')
    parser.add_argument('--embedding-cache', type=Path, help='Reuse synthetic vectors from an earlier fixture database')
    args = parser.parse_args()
    cfg = None
    probe = None
    if args.embedding_model:
        if not args.embedding_url:
            parser.error('--embedding-url is required with --embedding-model')
        from openai import OpenAI, APIStatusError
        cfg = {'embedding_model': args.embedding_model, 'base_url': args.embedding_url.rstrip('/'),
               'api_key': getpass.getpass('Embedding API key: ')}
        try:
            with OpenAI(api_key=cfg['api_key'], base_url=cfg['base_url'], timeout=30, max_retries=0) as client:
                response = client.embeddings.create(model=args.embedding_model, input=['合成记忆召回连接测试'])
            probe = {'model': response.model, 'dimensions': len(response.data[0].embedding),
                     'tokens': response.usage.total_tokens}
            print(json.dumps({'embedding_probe': probe}), flush=True)
        except APIStatusError as error:
            print(json.dumps({'embedding_probe_http_status': error.status_code,
                              'error_code': getattr(error, 'code', None)}), flush=True)
            raise SystemExit(1) from None
    categories = ['recent', 'remote_archive', 'remote_raw', 'correction', 'paraphrase',
                  'multihop', 'permission', 'unknown']
    with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
        store = storage.Store('sqlite:///' + (Path(directory) / 'benchmark.db').as_posix())
        stack.callback(store.engine.dispose)
        stack.enter_context(patch.object(storage, '_STORE', store))
        stack.enter_context(patch.object(retrieval, 'embedding_config', return_value=cfg))
        stack.enter_context(patch.dict(os.environ, {'RUN_MAINTENANCE_WORKER': 'false',
                                                  'RUN_ROLE_SCHEDULER': 'false'}))
        cache_entries = 0
        if args.embedding_cache:
            import sqlite3
            with closing(sqlite3.connect(args.embedding_cache.resolve().as_uri() + '?mode=ro', uri=True)) as cached:
                saved = cached.execute('SELECT id,user_id,vector,created_at FROM chat_memory_embeddings').fetchall()
            with Session(store.engine) as db:
                db.add_all(retrieval.Embedding(id=identity, user_id=user, vector=json.loads(vector), created_at=stamp)
                           for identity, user, vector, stamp in saved)
                db.commit()
            cache_entries = len(saved)
        rows = [run_case(store, category, i, args.distractors)
                for category in categories for i in range(10)]
        from backend.app.infrastructure import model_usage, task_health
        from sqlalchemy import select
        model_usage.flush(force=True)
        usage = model_usage.report('benchmark')['categories'].get('embedding', {})
        with Session(store.engine) as db:
            errors = list(db.execute(select(task_health.Failure.stage, task_health.Failure.error_type)))
        diagnostics = {'embedding_usage': usage, 'retrieval_errors': [dict(row._mapping) for row in errors]}
        if cfg:
            # This fixture database contains synthetic texts and cached vectors only.
            # Keep it for offline threshold analysis without repeating API calls.
            import sqlite3
            args.output.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(Path(directory) / 'benchmark.db')) as source:
                with closing(sqlite3.connect(args.output / 'fixture.db')) as destination:
                    source.backup(destination)
    positives = [row for row in rows if row['kind'] == 'positive']
    hits = sum(row['hits'] for row in positives)
    relevant = sum(len(row['gold_ids']) for row in positives)
    summary = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
               'mode': 'hybrid real embeddings; retrieval layer only' if cfg else 'BM25 fallback; embeddings disabled; retrieval layer only',
               'embedding_probe': probe,
               'reused_synthetic_embedding_cache_entries': cache_entries,
               'diagnostics': diagnostics,
               'distractors_per_query': args.distractors,
               'positive_queries': len(positives), 'gold_evidence_count': relevant,
               'retrieved_gold_count': hits, 'micro_recall_at_3': hits / relevant,
               'complete_queries': sum(row['complete'] for row in positives),
               'category_metrics': {}}
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['category']].append(row)
    lines = ['# Memory recall benchmark', '',
             'Synthetic data, isolated SQLite, ' + ('real Embedding API enabled.' if cfg else 'BM25 fallback, no external model calls.'),
             'The production role_memory.remember path is called with a 3000-character total budget',
             'and a 1200-character recall budget. Each positive query has labeled evidence IDs.',
             'Recall@3 is measured on the dedicated recall output, which is capped at three records.',
             'Micro recall counts each required evidence record, including both records in multi-hop cases.',
             'Answer generation, automatic extraction and final prompt admission are not evaluated.', '',
             f'Each case contains {args.distractors} distractor important facts about other locations.', '',
             '| Category | Queries | Gold found / total | Recall@3 | Complete queries |',
             '| --- | ---: | ---: | ---: | ---: |']
    for category, cases in grouped.items():
        total = sum(len(row['gold_ids']) for row in cases)
        found = sum(row['hits'] for row in cases)
        complete = sum(bool(row['complete']) for row in cases)
        metric = {'queries': len(cases), 'gold': total, 'found': found,
                  'recall_at_3': found / total if total else None,
                  'complete_queries': complete,
                  'forbidden_returned': sum(row['forbidden_returned'] for row in cases),
                  'nonempty': sum(row['nonempty'] for row in cases)}
        summary['category_metrics'][category] = metric
        rate = f'{100 * found / total:.1f}%' if total else 'N/A'
        lines.append(f'| {category} | {len(cases)} | {found}/{total} | {rate} | {complete} |')
    lines += ['', f'Micro Recall@3: {hits}/{relevant} = {100 * hits / relevant:.1f}%.',
              f'Complete positive queries: {summary["complete_queries"]}/{len(positives)}.', '',
              'Each category has ten constructed cases. Aggregate results depend on this case mix.',
              'Remote raw cases put the gold record behind 120 newer messages without an archive entry.',
              'Remote archive cases supply an already extracted fact. Permission cases target another',
              'role private memory. Unknown cases have no correct source; a returned distractor is',
              'reported as nonempty retrieval, without inferring the final model would hallucinate.']
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'results.json').write_text(json.dumps({'summary': summary, 'cases': rows},
                                                      ensure_ascii=False, indent=2), encoding='utf-8')
    (args.output / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
