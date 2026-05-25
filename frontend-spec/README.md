# Frontend Specification Files for Gemini 3

本目录包含为 Gemini 3 构建 OSINT Hunter 前端所需的全部指示文件。

## 文件说明

| 文件 | 用途 | Gemini 3 阅读优先级 |
|---|---|---|
| `FRONTEND_REQUIREMENTS.md` | **主文件** — 完整的前端构建要求和详细设计 | 🔴 必读 |
| `API_SPEC.md` | 全部 REST API 端点、请求/响应格式 | 🔴 必读 |
| `PAGE_SPECS.md` | 每个页面的布局和交互详细说明 | 🔴 必读 |
| `PROJECT_SPEC.md` | 项目背景、技术栈、架构总览 | 🟡 参考 |
| `QUICK_REFERENCE.md` | 快速参考卡片 (API 速查 + 颜色速查) | 🟢 速查 |

## 使用方式

将本目录的全部文件提供给 Gemini 3，让它在 `E:\资料\董\agent\osint-hunter-lc\frontend\` 目录下生成完整的前端项目。

## 后端启动

```bash
cd E:\资料\董\agent\osint-hunter-lc
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 前端启动 (Gemini 3 生成后)

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器运行在 `http://localhost:5173`，通过 Vite proxy 转发 API 请求到后端 `http://localhost:8000`。
