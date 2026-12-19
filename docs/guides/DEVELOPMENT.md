# 开发与测试

先按[本地启动](../../README.md#本地启动)安装依赖。下列命令从仓库根目录执行，前端构建结果写入 `static/web/`，由 FastAPI 提供。不要手动编辑构建产物。

## 前端

```sh
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
```

需要热更新时，在后端运行于 8788 端口的情况下执行 `npm --prefix frontend run dev`，打开终端提示的地址。Vite 代理 API 和头像资源。改动通知脚本、路由或构建配置后，用生产构建再次检查。

## 后端

测试使用 Python 标准库 unittest。以下命令关闭定时调度与后台维护，避免它们和测试任务同时处理消息。

### Windows PowerShell

```powershell
$env:RUN_ROLE_SCHEDULER = 'false'
$env:RUN_MAINTENANCE_WORKER = 'false'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

### macOS / Linux

```bash
RUN_ROLE_SCHEDULER=false RUN_MAINTENANCE_WORKER=false .venv/bin/python -m unittest discover -s tests -v
```

只检查角色和记忆范围时，在上述命令末尾加 `-p "test_role_memory.py"`。常规发现规则只运行 `test*.py`，真实服务探测脚本和付费模型基准需单独运行。

## 浏览器回归

先构建前端，再执行以下命令。Playwright 在本机 8799 端口启动[隔离服务](../../tests/e2e_server.py)，创建临时 SQLite 库和测试账号。请保留仓库根目录下的 `.venv`。

```sh
npm --prefix frontend run test:e2e
```

Windows 默认使用 Edge，若使用 Chrome，先在 PowerShell 执行 `$env:COMPANION_TEST_BROWSER = 'chrome'`。其他平台默认使用 Chromium，可在 `frontend/` 下执行 `npx playwright install chromium` 安装。

- [会话与导航](../../frontend/e2e/site.spec.ts)覆盖注册、登录、消息同步、私聊草稿、输入法和窄屏布局。
- [目标讨论](../../frontend/e2e/goals.spec.ts)、[图片](../../frontend/e2e/images.spec.ts)和[语音](../../frontend/e2e/voices.spec.ts)检查配置与交互。
- [GitHub Actions](../../.github/workflows/checks.yml)在涉及代码的拉取请求中执行前端单测、构建和选定的后端回归。仅改文档、角色文本、样式或静态资源时跳过。直接推送主分支时，较大改动可从 Actions → Checks → Run workflow 手动触发。浏览器回归与召回基准单独执行。

测试产物位于 `.test-tmp/`。提交演示图前请使用独立账号和示例消息，检查是否有个人信息、接口地址或密钥。
