# Xiangban · Online companionship

[简体中文](README.md) · [Local setup](#local-setup) · [Architecture](#architecture) · [Experiments](#experiments) · [Security (中文)](SECURITY.md)

Xiangban is a self-hosted multi-agent app for everyday emotional support. Its three virtual companions know they are chatting with you online. They can listen and help you plan a day out without pretending to meet you in person. Lin Wan notices the little things, Qiao Yi loves a good joke, and Shen Qing is candid and dryly funny. Chat privately or join them at the Window Table, where each companion can chime in or sit out.

![Xiangban conversation list with sample messages](docs/screenshots/home.png)

<details>
<summary>Mobile home and group chat with sample messages</summary>

<p align="center">
  <img src="docs/screenshots/home-mobile.png" width="260" alt="相伴手机首页">
  <img src="docs/screenshots/group-mobile.png" width="260" alt="伙伴群聊">
</p>

</details>

Use a direct chat to share preferences or update a plan. Group goal mode helps the conversation converge on a decision. You can pause proactive contact separately from browser notifications. Voice, image generation and vector search are optional.

Save a favorite line from a chat, search it by speaker or keyword, and add it to your mood journal. Both collections are private to your account and stay outside character memory. Rain, waves and wind play locally with a sleep timer.

## Local setup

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
3. Select a companion or enter the group. Topic shortcuts prefill a message for you to edit before sending.

The web interface is in Chinese. [Default profiles](memory/) and [prompt rules](prompt/) are shared across the deployment. Personal settings belong in the corresponding direct chat.

## Architecture

The Vue 3 and TypeScript client and the MCP server share a FastAPI service. SQLAlchemy and Alembic support SQLite for local use and PostgreSQL with optional pgvector.

| Component | Design | Tests |
| --- | --- | --- |
| [Group coordinator](backend/app/runtime/group_coordinator.py) | LangGraph nominates speakers one by one using public context. Each delivered reply informs the next choice. | [Turns and silence](tests/test_actors.py) |
| [Role memory](backend/app/memory/role_memory.py) | Scope candidates by account, space, channel and role before keyword and optional vector ranking. | [Isolation](tests/test_role_memory.py) |
| [Prompt history](backend/app/memory/prompt_history.py) | Preserve a stable prefix and keep recent turns within the input budget. | [Context selection](tests/test_context_budget.py) |
| [Inbox](backend/app/conversations/chat_inbox.py) | Persist messages and reply tasks together. Use leases, stable IDs and receipts for retries. | [Delivery](tests/test_delivery_reliability.py) |

## Experiments

- [Hybrid retrieval](docs/design/MEMORY_RECALL_BENCHMARK.md) recovered 69 of 70 annotated evidence items in the top three, up from 60 with keyword retrieval alone. The synthetic set was also used for tuning. All ten unanswerable queries still returned weak matches. The experiment did not measure answer accuracy.
- [Prefix caching](docs/design/DEEPSEEK_CACHE_BENCHMARK.md) reached 71.9% and 82.0% cached actor input tokens in separate 20-turn synthetic replays with 12K and 24K input budgets. The larger budget also increased total input tokens.

## Development and deployment

See the [developer guide](docs/guides/DEVELOPMENT.md), [architecture notes](docs/design/ARCHITECTURE.md), [MCP guide](docs/guides/MCP.md) and [documentation index](docs/README.md) in Chinese. Deploy with the [Dockerfile](Dockerfile) or [Render Blueprint](render.yaml). The health endpoint is `/healthz`.
