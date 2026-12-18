# Memory recall implementation plan

Goal is to improve evidence recall while preserving role visibility and the append-only prompt prefix. The user approved PostgreSQL with pgvector and higher recall as the acceptance criterion.

Design uses canonical chat_messages as the source, including older records outside the recent 100-message window. Rank authorized raw records and facts together by relevance, preserve explicit fact supersession, and perform one bounded identifier follow-up. SQLite retains lexical and LlamaIndex compatibility. PostgreSQL stores a native vector projection beside the existing JSON embedding cache and performs exact cosine search over authorized candidates. Exact search supports multiple embedding dimensions without a model-specific approximate index.

- [x] Add regression tests for recent evidence displaced by facts, old raw records, identifier follow-up, and private records.
- [x] Expand authorized original retrieval, unify ranking, and add bounded follow-up.
- [x] Add a data-preserving PostgreSQL pgvector migration and retrieval backend with SQLite fallback.
- [x] Warm raw-record embeddings after successful context compression using the existing bounded background queue.
- [x] Repeat the unchanged lexical benchmark and relevant unit tests. Record real embedding and PostgreSQL integration availability separately.

Evidence includes 42.9% -> 85.7% lexical Recall@3, 51 final related regression tests passed, and an isolated PGlite/pgvector 0.8.7 integration through psycopg. Local embedding_model is empty. Synthetic vectors validate the SQL backend only. Final verification covers expanded question triggers, migration head, long-record tail excerpts, Chinese-adjacent identifiers and a competing cache insert. Independent review identified the long-record and concurrency gaps; both were fixed and verified.

Constraints include no production data reset, no credentials in artifacts, no synthetic embedding score presented as model quality, and no automatic push. Existing legacy schema assertion and scene-parser failures are baseline defects. New migration tests must assert the current Alembic head rather than a historical revision.

Implementation proceeds inline using executing-plans and test-driven-development. Whole-story raw scanning is a correctness-first approach for the current scale. pgvector exact search is the initial backend, with an approximate index deferred until embedding dimensions and corpus scale justify it.
