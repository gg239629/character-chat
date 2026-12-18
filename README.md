# 相伴 · Multi-Agent 智能陪伴系统

**简体中文** · [English](README.en.md)

相伴是一套面向日常交流和长期关系的全栈 **Personal Agent / AI 陪伴系统**。用户可以与小婉、小研、小柳三位拥有独立个性、模型配置与记忆视角的 AI 伙伴私聊，也可以在「大家一起」中让多位 Agent 自然接话、分享想法、协助商量计划。

系统以 LangGraph 动态调度、四层上下文、权限优先的混合记忆检索和持久化消息投递为基础，支撑多轮对话、长期记忆、个性化陪伴、任务讨论、主动联系与多模态交流。Web 端还提供体验场景、人工 Rubric 评分、正向 Case / Bad Case 记录和 JSON 导出。外部客户端可通过 MCP 接入统一服务层。

[使用手册](docs/guides/COMPANION_GUIDE.md) · [体验评测手册](docs/guides/EXPERIENCE_EVALUATION.md) · [核心架构](#核心架构) · [实测基准](#实测基准) · [本地启动](#本地启动)

## 产品功能

| 场景 | 产品入口与能力 |
| --- | --- |
| 多轮陪伴 | 主页提供三个独立私聊与一个多人群聊。角色结合近期对话、个性与关系背景自然回应，群聊支持发言与静默。 |
| 任务协助 | 群聊「设置 → 群聊 → 目标模式」围绕用户本轮目标推进讨论；可以明确委托角色在群聊或私聊间传话。目标完成、信息不足或等待结果时结束或暂停。 |
| 长期记忆 | 角色在权限范围内使用历史原文、归档事实和相关记忆。支持事实变更与编号关联追查；可从「记忆与偏好」进入聊天或导出近期档案。 |
| 个性化 | 各伙伴的人设、关系背景、公开简介、头像、模型和回复方式均可在对应私聊设置中调整。用户也可在聊天中表达偏好并观察后续适配。 |
| 主动关怀 | 伙伴根据已建立对话和近期活动考虑主动联系。用户可在主页管理主动消息、独立授权设备通知；后台提供真实投递与重复消息保护。 |
| 多模态 | 支持图片任务与语音回复，根据配置使用异步生成、持久化结果及文字回退。 |
| 体验评测 | 预置多轮对话、任务协助、长期记忆、个性化、主动服务、记忆权限六类场景。以真实聊天为依据手动记录评分、问题分类、证据和判断理由，记录保存在本机并支持导出。 |

## 核心架构

```mermaid
flowchart TB
    subgraph Entry["陪伴交互与权限层"]
        Web["Vue 3 · 多人陪伴 / 独立私聊"] --> HTTP["FastAPI · 账号会话与通道鉴权"]
        Client["外部 MCP 客户端 / 工作流"] --> MCP["MCP · 凭据隔离与请求/Token 双配额"]
        HTTP --> Service["CharacterService · 统一多 Agent 服务"]
        MCP --> Service
    end

    subgraph Runtime["持久化编排与逐轮动态调度"]
        Service --> Inbox["消息与待回复任务同事务落库"]
        Inbox --> Graph["LangGraph StateGraph · 轻量状态校验与执行"]
        Graph --> Route{"会话通道"}
        Route -->|"单 Agent 私聊"| Actor["单 Agent 生成"]
        Route -->|"多 Agent 群组"| Group["公开调度子图 · 逐条提名发言者"]
        Group --> Actor
        Actor --> Context["四层上下文装配 · Prefix Caching 友好"]
        Context --> Model["OpenAI 兼容接口 · 按角色独立路由模型"]
        Model --> Delivery["固定 ID 幂等落库 · 租约校验与回执"]
        Delivery -.->|"读到最新真实发言后重判下一位"| Group
    end

    subgraph State["四级权限记忆、世界状态与后台维护"]
        ACL["四级权限前置过滤<br/>User / Story / Channel / Actor"] --> Recall["BM25 + 可选向量混合检索（SQLite / pgvector）<br/>+ 编号关联追查"]
        Recall --> Context
        World["当前场景状态 · 已确认事件与知情范围"] --> Context
        Delivery --> Worker["后台维护 · 冻结摘要 / 归档 / 向量预热"]
        Worker --> World
        Worker --> ACL
        DB[("SQLite / PostgreSQL (pgvector)")] --- Inbox
        DB --- Delivery
        DB --- World
        DB --- ACL
        Checkpoint[("LangGraph Checkpointer")] --- Graph
    end

    Delivery --> Events["SSE 无正文刷新信号 · 前端增量拉取"]
    Events --> Web
```

## 核心能力

| 模块 | 实现要点 |
| --- | --- |
| **四层上下文与 Prefix Caching** | 采用「固定规则与核心档案 + 冻结摘要 + 同通道追加历史 + 动态召回证据后置」四层布局，按 Token 预算整轮渐进压缩并去重动态区，维持 KV Cache 前缀稳定，全链路统计供应商返回的 `prompt_cache_hit_tokens` 并输出命中率。 |
| **权限优先的混合记忆检索** | 严格遵循 `User / Story / Channel / Actor` 四级权限前置过滤，再对全历史原文与归档事实执行 BM25 + 可选 LlamaIndex 向量混合排序（本地 SQLite 进程内索引 / 云端 PostgreSQL `pgvector`）及编号关联追查，支持最新变更覆盖旧事实与来源追溯。 |
| **逐轮动态调度与可靠投递** | 基于 LangGraph 编排只读公开上下文的调度节点与独立角色 Agent，实现「提名 → 自主发言或静默 → 真实落库 → 后续角色基于最新发言重判」循环，以发言与尝试上限防止空转；外层图仅存轻量标识，业务库以同事务提交、固定 ID 幂等与续租租约保障投递一致性。 |
| **多模态工具与 MCP 开放** | 以 Function Tool（`generate_image` / `send_voice`）承接异步持久化多模态生成（二进制入库、请求 ID 幂等、失败可重试）；以 Streamable HTTP 封装标准 MCP Server，提供凭据级独立会话空间及每日请求数 / Token 预留结算双重配额。 |
| **主动服务与目标讨论** | 背景调度根据角色记忆、状态及到期意图决定联系，执行前按目标通道检查重复与回执。群聊支持可选目标模式和真实跨窗口通信。 |

## 实测基准

以下为仓库已有的合成对话与检索基准记录，可通过 `scripts/benchmark_context.py`、`scripts/benchmark_memory_recall.py` 复跑。陪伴体验的自然度、偏好适配、主动服务有效性与实际任务表现需使用真实模型和人工评测场景另行验证。

| 评测维度 | 测试口径 | 实测结果 | 详细报告 |
| --- | --- | --- | --- |
| **长对话 Prefix Caching** | DeepSeek 官方 API · 20 轮合成会议对话重放 · 24K 输入预算（单次重放） | 前缀缓存整体命中率 **82.0%**（第 20 轮 **96.9%**），长程取消状态与编号回忆 **2/2** 全中 | [DEEPSEEK_CACHE_BENCHMARK.md](docs/design/DEEPSEEK_CACHE_BENCHMARK.md) |
| **混合记忆召回 & 权限隔离** | 80 条合成标注查询（干扰事实 / 久远原文 / 变更替代 / 同义改写 / 跨记录关联 / 权限负例）· 百炼 `text-embedding-v3` + `pgvector` | **Recall@3 达 98.6%（69/70）**，同义改写 **9/10**，跨权限负例 **0/10 越权召回** | [MEMORY_RECALL_BENCHMARK.md](docs/design/MEMORY_RECALL_BENCHMARK.md) |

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

1. 打开 [http://127.0.0.1:8788](http://127.0.0.1:8788)，首次使用终端显示的邀请码注册并登录。
2. 进入左下角 **设置 → 模型 → 文字**，填写接口地址、模型名称和 API Key，测试连接并保存（可选填写 Embedding 模型开启混合检索）。
3. 在陪伴首页打开「大家一起」或任意角色私聊，输入想聊的话题。可在「我的伙伴」调整个性和关系背景。
4. 「主动关怀」管理主动联系；「记忆与偏好」进入近期记忆管理；「体验评测」提供可直接进入聊天的案例流程和人工记录表单。

保留了原项目的角色档案及历史关系设定。用于独立演示时，请使用隔离的测试账号或测试数据库，先确认 `prompt/`、`memory/` 中的默认档案和各伙伴的人设设置符合所需的陪伴场景，采用虚构或脱敏测试信息。

## 部署与文档

仓库提供 `Dockerfile` 与 Render Blueprint（`render.yaml`），启动时通过 Alembic 自动升级数据库表结构，可通过 `/healthz` 检查健康状态。

| 主题 | 文档 |
| --- | --- |
| 产品使用 | [陪伴系统使用手册](docs/guides/COMPANION_GUIDE.md) · [体验评测与 Rubric 手册](docs/guides/EXPERIENCE_EVALUATION.md) |
| 架构与基准 | [项目架构](docs/design/ARCHITECTURE.md) · [DeepSeek 缓存实测](docs/design/DEEPSEEK_CACHE_BENCHMARK.md) · [混合召回评测](docs/design/MEMORY_RECALL_BENCHMARK.md) · [模型用量与效率](docs/design/EFFICIENCY.md) |
| 部署与持久化 | [数据库与迁移](docs/guides/DATABASE.md) · [账号与邀请注册](docs/guides/ACCOUNTS.md) |
| 会话与集成 | [群聊与私聊通道](docs/guides/CHAT_CHANNELS.md) · [MCP 接入](docs/guides/MCP.md) · [多模态生图](docs/guides/IMAGES.md) · [主动触达](docs/guides/ACTIVE_MESSAGES.md) |
| 完整索引 | [文档目录与维护命令](docs/README.md) |

前端基于 Vue 3 + TypeScript + Vite，后端基于 FastAPI + SQLAlchemy 2.0 + Alembic + LangGraph；本地默认 SQLite，云端支持 PostgreSQL（`pgvector`）。
