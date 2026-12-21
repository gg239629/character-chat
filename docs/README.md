# 相伴 · 文档导航

[本地启动](../README.md#本地启动) · [开发与测试](guides/DEVELOPMENT.md) · [用户手册](guides/COMPANION_GUIDE.md)

## 使用与部署

| 主题 | 文档 |
| --- | --- |
| 产品体验 | [陪伴系统用户手册](guides/COMPANION_GUIDE.md) · [用户体验评测与 Rubric](guides/EXPERIENCE_EVALUATION.md) |
| 账号 | [登录与邀请注册](guides/ACCOUNTS.md) |
| 会话通道 | [群组与私聊通道](guides/CHAT_CHANNELS.md) · [主动消息与通知](guides/ACTIVE_MESSAGES.md) · [主页设置](guides/HOME_SETTINGS.md) |
| 扩展与集成 | [多模态图片生成](guides/IMAGES.md) · [MCP 接入](guides/MCP.md) |
| 部署 | [安全与数据边界](../SECURITY.md) · [数据库与持久化](guides/DATABASE.md) |

## 架构、设计与评测

| 主题 | 文档 |
| --- | --- |
| 项目架构 | [目录、运行方式与测试](design/ARCHITECTURE.md) · [一条消息的生命周期](design/MESSAGE_LIFECYCLE.md) |
| 编排与记忆 | [异步消息链路](design/ASYNC_CHAT.md) · [多角色记忆与调度](design/MEMORY_SCOPE.md) · [角色间传话与回执](design/PEER_MESSAGING.md) |
| 实测基准 | [长对话前缀缓存实测](design/DEEPSEEK_CACHE_BENCHMARK.md) · [混合记忆召回评测](design/MEMORY_RECALL_BENCHMARK.md) · [上下文缓存对照](design/CONTEXT_CACHE_BENCHMARK.md) |
| 状态与效率 | [实时同步与行动](design/REALTIME.md) · [业务状态与事件](design/WORLD_STATE.md) · [模型用量](design/EFFICIENCY.md) |

## 维护命令

在仓库根目录使用已安装项目依赖的 Python 执行。

| 命令 | 用途 |
| --- | --- |
| `python -m scripts.manage_accounts --help` | 查看管理员绑定、密码重置和邀请码生成命令。 |
| `python -m scripts.configure_background` | 生成后台推送部署配置。 |
| `python -m scripts.bind_database` | 配置手动启动时使用的 PostgreSQL 连接。 |
| `python -m scripts.migrate_to_postgres` | 将本地 SQLite 数据复制到指定的 PostgreSQL 数据库。 |
