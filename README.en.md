# Xiangban · Multi-Agent AI Companion

[简体中文](README.md) · **English**

A full-stack **Personal Agent / AI companionship system** built for ongoing conversations and personalized interactions with three independent companions: Xiaowan, Xiaoyan, and Xiaoliu. Users can chat privately, share messages in a group, discuss daily tasks, and experience long-term memory and agent-initiated contact.

LangGraph orchestration, permission-first hybrid memory retrieval, prefix-cache-friendly context assembly, and durable message delivery support the companion experience. A manual review workspace lets users run real chat scenarios, apply a three-level rubric, capture positive and negative cases with evidence, and export their records. Web and external MCP clients share the same service layer.

[Architecture](#architecture) · [Benchmarks](#benchmarks) · [Local Setup](#local-setup) · [Deployment & Docs](#deployment-and-documentation)

## Companion Experience

| Area | Features |
| --- | --- |
| Multi-turn conversations | Three independent direct chats and a shared group. Each companion can participate or stay silent based on context. |
| Task assistance | Optional group goal mode for collaborative planning, and actual delegated messages between channels. Completion of external tasks requires corresponding evidence. |
| Long-term memory | Scoped retrieval of historical messages and archived facts, fact updates, linked identifiers, and recent memory export. |
| Personalization | Per-companion persona, relationship background, public profile, avatar, model and text/voice reply settings. |
| Proactive contact | Companion decisions based on prior conversations and activity, with an initiative switch and separate device notification permission. |
| Multimodal interaction | Persisted asynchronous image and voice generation when the relevant models are configured. |
| Experience review | Six guided scenarios covering conversation, task assistance, memory, preferences, proactive service and privacy, plus manual ratings, evidence, reasoning and local JSON export. |

## Architecture

```mermaid
flowchart TB
    subgraph Entry["Access & Permission Layer"]
        Web["Vue 3 · Group & Direct Channels"] --> HTTP["FastAPI · Account Session & Channel Auth"]
        Client["External MCP Clients"] --> MCP["MCP · Scoped Credentials & Request/Token Quotas"]
        HTTP --> Service["CharacterService · Unified Multi-Agent Service"]
        MCP --> Service
    end

    subgraph Runtime["Durable Orchestration & Turn-by-Turn Routing"]
        Service --> Inbox["Transactional Message & Reply Task Queue"]
        Inbox --> Graph["LangGraph StateGraph · Lightweight State & Execution"]
        Graph --> Route{"Channel"}
        Route -->|"Direct chat"| Actor["Single-Agent Generation"]
        Route -->|"Group chat"| Group["Public Coordinator Subgraph · Dynamic Speaker Nomination"]
        Group --> Actor
        Actor --> Context["4-Layer Context Assembly · Prefix-Cache Friendly"]
        Context --> Model["OpenAI-Compatible API · Per-Agent Model Routing"]
        Model --> Delivery["Idempotent Persistence · Lease & Receipts"]
        Delivery -.->|"Re-evaluate next speaker from latest persisted reply"| Group
    end

    subgraph State["Permission-First Memory, State & Maintenance"]
        ACL["4-Level Permission Pre-Filtering<br/>User / Story / Channel / Actor"] --> Recall["BM25 + Optional Vector Hybrid Retrieval<br/>(SQLite / pgvector) + ID-Linked Follow-up"]
        Recall --> Context
        World["Active Scene State · Confirmed Events & Visibility"] --> Context
        Delivery --> Worker["Background Maintenance · Frozen Summaries / Archiving / Vector Warmup"]
        Worker --> World
        Worker --> ACL
        DB[("SQLite / PostgreSQL (pgvector)")] --- Inbox
        DB --- Delivery
        DB --- World
        DB --- ACL
        Checkpoint[("LangGraph Checkpointer")] --- Graph
    end

    Delivery --> Events["SSE Refresh Signals · Incremental Sync"]
    Events --> Web
```

## Core Capabilities

| Module | Implementation |
| --- | --- |
| **4-Layer Context & Prefix Caching** | Organizes prompts into `Static Rules & Core Profile + Frozen Summaries + Append-Only History + Trailing Dynamic Evidence`, applies token-budget whole-turn compaction with dynamic deduplication, and tracks provider-reported `prompt_cache_hit_tokens` & hit rates. |
| **Permission-First Hybrid Retrieval** | Applies strict four-level pre-filtering (`User / Story / Channel / Actor`) before hybrid BM25 + LlamaIndex vector ranking (`SQLite` in-process / `PostgreSQL pgvector`) and ID-linked follow-up lookup, supporting fact superseding and traceability. |
| **Dynamic Routing & Delivery Reliability** | LangGraph coordinates a public-only router subgraph and independent role agents (`Nominate → Speak or Stay Silent → Persist & Re-enter`) with loop bounds; lightweight graph checkpoints pair with transactional DB idempotency and lease renewal. |
| **Multimodal Tools & MCP Server** | Tool-driven asynchronous multimodal generation (`generate_image` / `send_voice`) with DB binary persistence and idempotent request IDs; Streamable HTTP MCP Server with credential-scoped workspaces and daily request/token budgets. |

## Benchmarks

The following are previously recorded synthetic engineering benchmarks. Their scripts are provided under `scripts/`. User experience and the quality of actual companion interactions require separate real-model, human evaluation.

| Benchmark | Setup | Result | Report |
| --- | --- | --- | --- |
| **Long-Context Prefix Caching** | DeepSeek official API · 20-turn synthetic replay · 24K input budget | **82.0%** overall cache hit rate (**96.9%** on turn 20); **2/2** long-range recall questions accurate | [DEEPSEEK_CACHE_BENCHMARK.md](docs/design/DEEPSEEK_CACHE_BENCHMARK.md) |
| **Hybrid Memory Recall & ACL** | 80 synthetic queries (distractors, archival, updates, paraphrases, multi-hop IDs, ACL negatives) · `text-embedding-v3` + `pgvector` | **98.6% Recall@3 (69/70)**, **9/10** paraphrase recall, **0/10** unauthorized recalls | [MEMORY_RECALL_BENCHMARK.md](docs/design/MEMORY_RECALL_BENCHMARK.md) |

## Local Setup

Install Git, Node.js 22 (with npm), and `uv`, and prepare an OpenAI-compatible text model endpoint, model name, and API key.

### Windows

```powershell
git clone https://github.com/gg239629/character-chat.git
cd character-chat
powershell -ExecutionPolicy Bypass -File .\start_local.ps1
```

<details>
<summary>macOS / Linux</summary>

```bash
git clone https://github.com/gg239629/character-chat.git
cd character-chat
uv venv --python 3.13
uv pip install --python .venv/bin/python -r requirements.lock
npm --prefix frontend ci
npm --prefix frontend run build

export ENABLE_USER_ACCOUNTS=true
export REGISTRATION_MODE=invite
export REGISTRATION_INVITE_CODE="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(24))')"
printf 'Local registration invite: %s\n' "$REGISTRATION_INVITE_CODE"
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8788
```

</details>

1. Open [http://127.0.0.1:8788](http://127.0.0.1:8788), register with the printed invite code, and sign in.
2. Open **Settings → Model → Text**, configure your endpoint, model name, and API key, test, and save.
3. Open the group chat or a companion's direct chat on the home page. Customize personas and relationships from the companion page.
4. Manage proactive contact, access memory settings, or use the experience review scenarios to collect manual evaluation evidence.

The original character profiles and relationship backgrounds are included. For an independent demonstration, use an isolated test account or database and review the default files in `prompt/` and `memory/` as well as each companion's persona settings. Use fictional or redacted evaluation evidence.

## Deployment and Documentation

Includes `Dockerfile` and `render.yaml` with automatic Alembic migrations on startup and `/healthz` health checks.

| Topic | Documentation |
| --- | --- |
| Companion & Evaluation | [Companion user guide (Chinese)](docs/guides/COMPANION_GUIDE.md) · [Experience evaluation rubric (Chinese)](docs/guides/EXPERIENCE_EVALUATION.md) |
| Architecture & Benchmarks | [Architecture](docs/design/ARCHITECTURE.md) · [DeepSeek Cache Benchmark](docs/design/DEEPSEEK_CACHE_BENCHMARK.md) · [Recall Benchmark](docs/design/MEMORY_RECALL_BENCHMARK.md) · [Efficiency](docs/design/EFFICIENCY.md) |
| Deployment & Persistence | [Database & Migrations](docs/guides/DATABASE.md) · [Accounts & Invite Registration](docs/guides/ACCOUNTS.md) |
| Channels & Integrations | [Chat Channels](docs/guides/CHAT_CHANNELS.md) · [MCP Integration](docs/guides/MCP.md) · [Image Generation](docs/guides/IMAGES.md) · [Proactive Messages](docs/guides/ACTIVE_MESSAGES.md) |
| Full Index | [Documentation & Maintenance Commands](docs/README.md) |

Built with Vue 3, TypeScript, Vite, FastAPI, SQLAlchemy 2.0, Alembic, and LangGraph, with SQLite locally and PostgreSQL (`pgvector`) in cloud deployments.
