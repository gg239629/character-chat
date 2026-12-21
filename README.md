# 相伴 · 线上心灵陪伴

[本地启动](#本地启动) · [使用手册](docs/guides/COMPANION_GUIDE.md) · [核心架构](#核心架构) · [实验记录](#实验记录) · [安全与隐私](SECURITY.md) · [English](README.en.md)

相伴是一款可自托管的多 Agent 线上陪伴应用。林晚心细，有点护短。乔一爱接梗，沈青话少，有自己的主意。你可以单独聊，也可以在群聊「靠窗那桌」分享一天里的小事。

![相伴桌面端，最近会话、群聊与话题入口](docs/screenshots/home.png)

<details>
<summary>查看手机首页、群聊、日记与环境音 · 截图使用示例内容</summary>

<p align="center">
  <img src="docs/screenshots/home-mobile.png" width="260" alt="相伴手机首页">
  <img src="docs/screenshots/group-mobile.png" width="260" alt="伙伴群聊">
</p>
<p align="center">
  <img src="docs/screenshots/diary-mobile.png" width="260" alt="心情日记">
  <img src="docs/screenshots/sound-mobile.png" width="260" alt="环境音与定时关闭">
</p>

</details>

## 从一句心里话开始

> 这周下班回到家，连喜欢的歌都懒得放了。

三位伙伴知道自己在屏幕的另一端。你可以只说说最近的感受，等想做点什么时，再请她们一起想个轻松的周末安排。她们能在聊天里陪你商量，现实中的决定和行动由你来做。

想单独聊，就点开一位伙伴。你可以告诉她喜欢的称呼、纠正过时的计划，也可以暂停伙伴主动发来的消息。角色有各自的私聊记录，群聊调度只使用公开信息。语音和图片按需配置。

### 聊天之外

- **心情日记**　选一天，记下心情和一件小事。月历上的彩点标出写过的日子。
- **我的收藏**　点消息时间旁的书签保存原话，按名字或关键词查找，也可以摘进今天的日记。
- **环境音**　戴上耳机听细雨、潮声或晚风。聊天时可以继续播放，支持定时关闭。

日记与收藏按账号单独保存，不参与角色记忆和回复生成。

## 本地启动

准备 Git、Node.js 22（含 npm）、`uv`，以及一套可用的 OpenAI 兼容文字模型配置（接口地址、模型名称和 API Key）。

### Windows

```powershell
git clone https://github.com/gg239629/character-chat.git
cd character-chat
powershell -ExecutionPolicy Bypass -File .\start_local.ps1
```

脚本会自动创建项目内 Python 环境、安装锁定依赖、构建 Vue 前端并启动本地服务。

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
printf '本地注册邀请码：%s\n' "$REGISTRATION_INVITE_CODE"
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8788
```

</details>

1. 打开 [本地页面](http://127.0.0.1:8788)，使用启动时生成的邀请码注册并登录。
2. 在 **设置 → 模型 → 文字** 填入接口地址、模型名和密钥，测试连接后保存。向量检索、语音和生图均为可选项。
3. 选择群聊或私聊。点击首页话题只会预填输入框，确认后再发送。

[默认角色档案](memory/)和[对话规则](prompt/)由同一部署的用户共用。个人偏好请在私聊设置里填写。请勿把真实聊天、密钥或本地数据库提交到仓库。

## 核心架构

Vue 3 与 TypeScript 提供聊天界面。FastAPI 接收请求，LangGraph 编排回复，SQLAlchemy 和 Alembic 管理存储。本地默认使用 SQLite，也支持 PostgreSQL 与 pgvector。

```mermaid
flowchart LR
    A[Web / MCP] --> B[FastAPI]
    B --> C[(消息与待回复任务)]
    C --> D{LangGraph}
    D -->|私聊| F[角色生成]
    D -->|群聊| E[选择发言者]
    E --> F
    G[权限过滤与记忆检索] --> F
    F --> H[消息落库与回执]
    H -.群聊继续.-> E
    H --> I[SSE 通知与增量拉取]
```

| 设计问题 | 实现 | 对应测试 |
| --- | --- | --- |
| 谁来接下一句？ | [群聊调度](backend/app/runtime/group_coordinator.py)按最新已送达消息逐次提名。角色可以保持沉默，单轮限制发言和尝试次数。 | [发言顺序与静默](tests/test_actors.py) |
| 角色可以回忆哪些信息？ | [角色记忆](backend/app/memory/role_memory.py)按账号、空间、会话和角色限定候选，再做[关键词与向量检索](backend/app/memory/retrieval.py)。 | [私聊隔离](tests/test_role_memory.py) |
| 长对话如何控制输入成本？ | [上下文装配](backend/app/memory/prompt_history.py)将稳定档案、冻结摘要、对话历史和本轮证据分开，按预算保留完整轮次。 | [上下文预算](tests/test_context_budget.py) |
| 重试时怎样避免重复投递？ | [收件任务](backend/app/conversations/chat_inbox.py)将消息和任务一起持久化，结合租约、稳定标识与回执处理重试。[执行图](backend/app/runtime/graph.py)只保存标识与状态。 | [投递与租约](tests/test_delivery_reliability.py) |
| 手账如何与角色记忆分开？ | [手账接口](backend/app/api/notebook.py)按当前账号读写日记与收藏，使用[独立数据表](migrations/versions/0008_notebook.py)。 | [手账与收藏交互](frontend/e2e/notebook.spec.ts) |

## 实验记录

以下是历史合成场景的单次实验，配置和复现步骤见各自报告。

- [混合记忆召回](docs/design/MEMORY_RECALL_BENCHMARK.md) · 同一组标注数据上，关键词检索命中 60/70 条证据，引入向量后命中 69/70 条，Micro Recall@3 为 **98.6%**。参数在该组数据上调过，10 个无答案问题仍会返回弱相关候选，最终回答是否正确需另测。
- [长对话缓存](docs/design/DEEPSEEK_CACHE_BENCHMARK.md) · 对同一段 20 轮对话分别重放，12K 和 24K 输入预算下，角色输入缓存命中率分别为 **71.9%** 和 **82.0%**。扩大预算也增加了输入总量，实际成本取决于供应商计价和输出长度。

## 开发与部署

- [测试与本地开发](docs/guides/DEVELOPMENT.md) · [一条消息的生命周期](docs/design/MESSAGE_LIFECYCLE.md) · [架构说明](docs/design/ARCHITECTURE.md) · [体验评测](docs/guides/EXPERIENCE_EVALUATION.md)
- [账号与邀请](docs/guides/ACCOUNTS.md) · [数据库迁移](docs/guides/DATABASE.md) · [MCP 接入](docs/guides/MCP.md) · [全部文档](docs/README.md)

部署可使用 [Dockerfile](Dockerfile) 或 [Render Blueprint](render.yaml)。服务启动时执行数据库迁移，健康检查路径为 `/healthz`。
