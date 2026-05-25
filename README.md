# OSINT Hunter — 自动化威胁情报爬取与分析系统

> Automated Threat Intelligence Crawling & Analysis System

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://www.langchain.com/langgraph)
[![Next.js](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 中文文档

### 项目简介

OSINT Hunter 是一个基于 LangGraph 编排的自动化威胁情报收集、标准化、翻译、分析与报告系统。它从 20+ 个国内外威胁情报源自动抓取数据，通过 LLM（DeepSeek）进行内容翻译和深度分析，最终生成结构化的情报报告，并支持通过飞书 Webhook 推送每日安全简报。

### 核心特性

- **多源情报聚合**: 覆盖 NVD、CISA KEV、AlienVault OTX、ExploitDB、ThreatFox、URLScan、The Hacker News、Unit 42、Talos、FortiGuard 等 20+ 情报源
- **LangGraph 流水线编排**: 6 阶段 DAG 流水线 — 爬取 → 标准化 → 翻译 → 分析 → 报告生成 → 入库
- **LLM 深度分析**: 基于 DeepSeek 大模型完成英译中、IOC 提取、威胁等级评估、攻击类型分类
- **定时调度**: APScheduler 支持自定义爬取间隔和每日简报推送
- **飞书集成**: 日报自动推送至飞书群，支持交互式卡片消息
- **Dashboard 可视化**: 提供情报趋势、来源分布、全文搜索等数据看板
- **重放测试框架**: 内建 HTTP / LLM / 文件系统拦截器，支持确定性回归测试
- **双模式运行**: 同时支持 CLI 命令行和 Web API 两种使用方式

### 架构概览

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Next.js 15)                  │
│              Dashboard / Intel List / Briefing            │
├─────────────────────────────────────────────────────────┤
│                   API Layer (FastAPI)                     │
│         REST API (/api/v1/*) + SSR Pages + Webhooks       │
├─────────────────────────────────────────────────────────┤
│            Orchestration Layer (LangGraph)                │
│     StateGraph: crawl → normalize → translate             │
│                 → analyze → report → finish               │
│          + APScheduler for scheduled tasks                │
├─────────────────────────────────────────────────────────┤
│              Intelligence Pipeline (5 Stages)             │
│   Collect (20+ sources) → Normalize (dedup/IOC extract)   │
│     → Translate (DeepSeek EN→ZH) → Analyze (TTP/severity) │
│                    → Report (Markdown)                    │
├─────────────────────────────────────────────────────────┤
│              Infrastructure Layer                         │
│   SQLite + FTS5 | DeepSeek API | Playwright | Scrapling   │
└─────────────────────────────────────────────────────────┘
```

### 快速开始

#### 环境要求

- Python 3.12+
- Node.js 18+ (前端)
- DeepSeek API Key

#### 1. 克隆并安装依赖

```bash
git clone https://github.com/Eurus061/OSINT_Hunter.git
cd OSINT_Hunter

# 后端
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install uv
uv pip install -e ".[dev]"

# 前端
cd new_frontend
npm install
cd ..
```

#### 2. 配置环境变量

```bash
cp .env.example .env  # 参考下方配置说明
```

`.env` 文件配置示例:

```env
DEEPSEEK_API_KEY=sk-your-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DATABASE_URL=sqlite+aiosqlite:///data/osint.db
CRAWL_CONCURRENCY=5
CRAWL_PROXY=http://127.0.0.1:7890   # 可选，针对网络受限环境
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx  # 可选
DAILY_BRIEFING_TIME=09:00
```

#### 3. 启动服务

```bash
# 后端 API (端口 8000)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 前端开发服务器 (端口 3000)
cd new_frontend && npm run dev

# CLI 模式 (单次任务)
uv run python -m app.main --keywords "ransomware,APT29" --time-range 24h
```

#### 4. 访问页面

| 页面 | URL |
|------|-----|
| Dashboard | http://localhost:3000/dashboard |
| 情报列表 | http://localhost:3000/intel |
| 调度管理 | http://localhost:3000/schedules |
| 每日简报 | http://localhost:3000/daily-briefing |
| API 文档 | http://localhost:8000/docs |

### CLI 使用

```bash
# 基础用法
uv run python -m app.main --keywords "CVE,vulnerability,exploit" --time-range 7d

# 指定目标类型
uv run python -m app.main --keywords "ransomware" --target-type ioc

# 输出报告到文件
uv run python -m app.main --keywords "APT29" --output report.md
```

参数说明:
| 参数 | 说明 | 可选值 |
|------|------|--------|
| `--keywords` | 搜索关键词，逗号分隔 | 必填 |
| `--time-range` | 时间范围 | `24h` / `7d` / `30d` |
| `--target-type` | 情报类型 | `ioc` / `ttp` / `event` / `all` |
| `--output` | 报告保存路径 | 可选 |

### API 端点概览

#### 任务管理
| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/v1/tasks` | 创建爬取任务 |
| POST | `/api/v1/tasks/latest` | 一键抓取今日最新情报 |
| GET | `/api/v1/tasks/{id}` | 查询任务状态 |
| GET | `/api/v1/tasks` | 任务列表 |
| POST | `/api/v1/tasks/{id}/retry` | 重试失败任务 |

#### 情报查询
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/v1/intel` | 情报列表 (支持搜索/筛选) |
| GET | `/api/v1/intel/{id}` | 情报详情 (含 IOC) |

#### 统计分析
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/v1/stats` | 总体统计 |
| GET | `/api/v1/stats/trend` | 趋势数据 (近N天) |
| GET | `/api/v1/stats/sources` | 情报来源分布 |

#### 调度管理
| 方法 | 端点 | 说明 |
|------|------|------|
| GET/POST | `/api/v1/schedules/crawl` | 爬取调度 CRUD |
| PUT/DELETE | `/api/v1/schedules/crawl/{id}` | 更新/删除爬取调度 |
| POST | `/api/v1/schedules/crawl/{id}/run` | 手动触发调度 |
| GET/POST | `/api/v1/schedules/briefing` | 简报推送调度 CRUD |

#### 系统
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 (DB/LLM/源状态) |
| GET | `/api/v1/daily-briefing` | 获取日报数据 |
| POST | `/api/v1/daily-briefing/send` | 手动推送日报 |

### 数据源列表

| 情报源 | 类型 | 说明 |
|--------|------|------|
| NVD (NIST) | 漏洞库 | 美国国家漏洞数据库 |
| CISA KEV | 漏洞库 | 已知被利用漏洞目录 |
| AlienVault OTX | 威胁情报 | 开源威胁情报社区 |
| ExploitDB | 漏洞库 | 漏洞利用数据库 |
| ThreatFox | IOC | 恶意软件 IOC 平台 |
| URLScan | 威胁情报 | URL 扫描与分析 |
| The Hacker News | 新闻 | 知名安全资讯站点 |
| BleepingComputer | 新闻 | 安全技术与新闻 |
| Unit 42 (Palo Alto) | 博客 | 知名安全厂商博客 |
| Talos Intelligence | 博客 | Cisco 威胁研究团队 |
| FortiGuard PSIRT | 公告 | Fortinet 安全公告 |
| Cisco Security RSS | 公告 | Cisco 安全公告 |
| MSRC | 公告 | 微软安全响应中心 |
| GitHub Security | 公告 | GitHub 安全公告 |
| 安全客 RSS | 资讯 | 中文安全资讯平台 |
| FreeBuf RSS | 资讯 | 中文安全媒体 |
| 嘶吼 RSS | 资讯 | 中文安全媒体 |
| 绿盟 RSS | 公告 | 中文安全厂商 |
| CircleID | 博客 | 网络安全资讯 |
| HackRead | 新闻 | 安全新闻媒体 |
| Recorded Future | 博客 | 威胁情报厂商 |

### 项目结构

```
osint-hunter-lc/
├── app/                        # 后端核心模块
│   ├── main.py                 # FastAPI 入口 + CLI
│   ├── config.py               # 配置管理 (pydantic-settings)
│   ├── graph.py                # LangGraph StateGraph 编排
│   ├── state.py                # AgentState 共享状态定义
│   ├── scheduler.py            # APScheduler 定时任务
│   ├── collector/              # 情报采集引擎
│   │   ├── engine.py           # Scrapling 并发爬取引擎
│   │   ├── base.py             # 采集器基类
│   │   └── sources/            # 20+ 情报源适配器
│   ├── nodes/                  # LangGraph 节点
│   │   ├── crawl_node.py       # 爬取节点
│   │   ├── normalize_node.py   # 标准化/去重节点
│   │   ├── translate_node.py   # LLM 翻译节点 (EN→ZH)
│   │   ├── analyze_node.py     # LLM 分析节点 (IOC/TTP/严重度)
│   │   ├── report_node.py      # 报告生成节点
│   │   └── finish_node.py      # 终止节点
│   ├── normalizer/             # 数据标准化
│   │   ├── cleaner.py          # HTML 清洗
│   │   ├── dedup.py            # 相似度去重
│   │   └── extractor.py        # IOC 正则提取
│   ├── llm/                    # LLM 封装
│   │   ├── chat_models.py      # DeepSeek Chat Model
│   │   └── prompts.py          # Prompt 模板
│   ├── database/               # 数据持久化
│   │   ├── models.py           # SQLAlchemy ORM
│   │   ├── crud.py             # CRUD + 全文搜索
│   │   └── engine.py           # 异步引擎
│   ├── replay/                 # 重放测试框架
│   │   ├── orchestrator.py     # 测试编排器
│   │   ├── store.py            # 录制存储
│   │   └── interceptors/       # HTTP/LLM/FS 拦截器
│   ├── webhooks/               # 飞书 Webhook 集成
│   │   └── feishu.py           # 卡片消息 + 日报推送
│   ├── templates/              # Jinja2 SSR 模板
│   └── static/                 # 静态资源
├── new_frontend/               # Next.js 15 前端
│   ├── app/                    # App Router 页面
│   ├── components/             # UI 组件
│   └── lib/                    # 工具函数
├── tests/                      # pytest 测试套件
├── frontend-spec/              # 前端设计规格文档
├── data/                       # 运行时数据 (DB/日志/报告)
├── pyproject.toml              # Python 项目配置
└── start_backend.bat           # Windows 启动脚本
```

### 运行测试

```bash
# 运行全部测试
uv run pytest

# 快速测试 (跳过慢速测试)
uv run pytest -m "not slow"

# 指定测试文件
uv run pytest tests/test_api.py -v

# 测试覆盖率
uv run pytest --cov=app --cov-report=html
```

### 技术栈

| 层级 | 技术选型 |
|------|----------|
| Web 框架 | FastAPI 0.115+ (async) |
| LLM 编排 | LangGraph 0.2+ (StateGraph DAG) |
| LLM 模型 | DeepSeek (via OpenAI-compatible API) |
| 数据库 | SQLite + SQLAlchemy 2.0 async + FTS5 |
| 任务调度 | APScheduler (AsyncIOScheduler) |
| 爬虫引擎 | Scrapling + Playwright |
| 缓存 | diskcache |
| 前端框架 | Next.js 15 + React 19 + Tailwind CSS 4 |
| 图表 | Recharts |
| UI 组件 | Radix UI + Lucide React |
| 测试 | pytest + pytest-asyncio + freezegun |
| 通知 | 飞书 Webhook 卡片消息 |

### 许可证

MIT License

---

## English Documentation

### Overview

OSINT Hunter is an automated threat intelligence collection, normalization, translation, analysis, and reporting system powered by LangGraph orchestration. It aggregates data from 20+ threat intelligence sources, leverages DeepSeek LLM for content analysis and translation, generates structured intelligence reports, and supports Feishu (Lark) daily briefing push notifications.

### Key Features

- **Multi-Source Aggregation**: 20+ sources including NVD, CISA KEV, AlienVault OTX, ExploitDB, ThreatFox, URLScan, The Hacker News, Unit 42, Talos, FortiGuard, and more
- **LangGraph Pipeline**: 6-stage DAG — crawl → normalize → translate → analyze → report
- **LLM-Powered Analysis**: IOC extraction, severity assessment, attack type classification, and English-to-Chinese translation via DeepSeek
- **Scheduled Crawling**: APScheduler with configurable intervals and cron-based daily briefing delivery
- **Feishu Integration**: Automated daily briefing push via webhook with interactive card messages
- **Dashboard & Visualization**: Intel trends, source distribution charts, full-text search
- **Replay Testing Framework**: Built-in HTTP/LLM/filesystem interceptors for deterministic regression tests
- **Dual-Mode Operation**: CLI and Web API interfaces

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Next.js 15)                  │
│              Dashboard / Intel List / Briefing            │
├─────────────────────────────────────────────────────────┤
│                   API Layer (FastAPI)                     │
│         REST API (/api/v1/*) + SSR Pages + Webhooks       │
├─────────────────────────────────────────────────────────┤
│            Orchestration Layer (LangGraph)                │
│     StateGraph: crawl → normalize → translate             │
│                 → analyze → report → finish               │
│          + APScheduler for scheduled tasks                │
├─────────────────────────────────────────────────────────┤
│              Intelligence Pipeline (5 Stages)             │
│   Collect (20+ sources) → Normalize (dedup/IOC extract)   │
│     → Translate (DeepSeek EN→ZH) → Analyze (TTP/severity) │
│                    → Report (Markdown)                    │
├─────────────────────────────────────────────────────────┤
│              Infrastructure Layer                         │
│   SQLite + FTS5 | DeepSeek API | Playwright | Scrapling   │
└─────────────────────────────────────────────────────────┘
```

### Quick Start

#### Prerequisites

- Python 3.12+
- Node.js 18+ (frontend)
- DeepSeek API Key

#### 1. Clone & Install

```bash
git clone https://github.com/Eurus061/OSINT_Hunter.git
cd OSINT_Hunter

# Backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install uv
uv pip install -e ".[dev]"

# Frontend
cd new_frontend
npm install
cd ..
```

#### 2. Configure Environment

```bash
cp .env.example .env
```

Example `.env`:

```env
DEEPSEEK_API_KEY=sk-your-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DATABASE_URL=sqlite+aiosqlite:///data/osint.db
CRAWL_CONCURRENCY=5
CRAWL_PROXY=http://127.0.0.1:7890   # Optional: for restricted networks
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx  # Optional
DAILY_BRIEFING_TIME=09:00
```

#### 3. Start Services

```bash
# Backend API (port 8000)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Frontend dev server (port 3000)
cd new_frontend && npm run dev

# CLI mode (single run)
uv run python -m app.main --keywords "ransomware,APT29" --time-range 24h
```

#### 4. Access Pages

| Page | URL |
|------|-----|
| Dashboard | http://localhost:3000/dashboard |
| Intel List | http://localhost:3000/intel |
| Schedules | http://localhost:3000/schedules |
| Daily Briefing | http://localhost:3000/daily-briefing |
| API Docs | http://localhost:8000/docs |

### CLI Usage

```bash
# Basic usage
uv run python -m app.main --keywords "CVE,vulnerability,exploit" --time-range 7d

# Filter by target type
uv run python -m app.main --keywords "ransomware" --target-type ioc

# Save report to file
uv run python -m app.main --keywords "APT29" --output report.md
```

| Argument | Description | Options |
|----------|-------------|---------|
| `--keywords` | Search keywords (comma-separated) | Required |
| `--time-range` | Time window | `24h` / `7d` / `30d` |
| `--target-type` | Intel type | `ioc` / `ttp` / `event` / `all` |
| `--output` | Report output path | Optional |

### API Endpoints

#### Tasks
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/tasks` | Create crawl task |
| POST | `/api/v1/tasks/latest` | One-click latest intel fetch |
| GET | `/api/v1/tasks/{id}` | Get task status |
| GET | `/api/v1/tasks` | List tasks |
| POST | `/api/v1/tasks/{id}/retry` | Retry failed task |

#### Intelligence
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/intel` | List intel (search/filter) |
| GET | `/api/v1/intel/{id}` | Intel detail with IOCs |

#### Statistics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/stats` | Overall statistics |
| GET | `/api/v1/stats/trend` | Trend data (N days) |
| GET | `/api/v1/stats/sources` | Source distribution |

#### Schedules
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/v1/schedules/crawl` | Crawl schedule CRUD |
| PUT/DELETE | `/api/v1/schedules/crawl/{id}` | Update/delete crawl schedule |
| POST | `/api/v1/schedules/crawl/{id}/run` | Trigger schedule manually |
| GET/POST | `/api/v1/schedules/briefing` | Briefing schedule CRUD |

#### System
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check (DB/LLM/sources) |
| GET | `/api/v1/daily-briefing` | Get daily briefing |
| POST | `/api/v1/daily-briefing/send` | Send briefing manually |

### Intelligence Sources

| Source | Type | Description |
|--------|------|-------------|
| NVD (NIST) | Vulnerability DB | National Vulnerability Database |
| CISA KEV | Vulnerability DB | Known Exploited Vulnerabilities |
| AlienVault OTX | Threat Intel | Open Threat Exchange |
| ExploitDB | Exploit DB | Exploit Database |
| ThreatFox | IOC | Malware IOC Platform |
| URLScan | Threat Intel | URL Scanner |
| The Hacker News | News | Security news |
| BleepingComputer | News | Tech & security news |
| Unit 42 | Blog | Palo Alto Networks research |
| Talos Intelligence | Blog | Cisco threat research |
| FortiGuard PSIRT | Advisory | Fortinet security advisories |
| Cisco Security RSS | Advisory | Cisco security advisories |
| MSRC | Advisory | Microsoft Security Response Center |
| GitHub Security | Advisory | GitHub Security Advisories |
| AnQuanKe RSS | News | Chinese security news |
| FreeBuf RSS | News | Chinese security media |
| SiHou RSS | News | Chinese security media |
| NSFOCUS RSS | Advisory | Chinese security vendor |
| CircleID | Blog | Internet infrastructure |
| HackRead | News | Security news media |
| Recorded Future | Blog | Threat intelligence vendor |

### Project Structure

```
osint-hunter-lc/
├── app/                        # Backend core
│   ├── main.py                 # FastAPI entry + CLI
│   ├── config.py               # Settings (pydantic-settings)
│   ├── graph.py                # LangGraph DAG orchestration
│   ├── state.py                # AgentState type definition
│   ├── scheduler.py            # APScheduler jobs
│   ├── collector/              # Intel collection engine
│   │   ├── engine.py           # Scrapling concurrent fetcher
│   │   ├── base.py             # Collector base class
│   │   └── sources/            # 20+ source adapters
│   ├── nodes/                  # LangGraph pipeline nodes
│   │   ├── crawl_node.py       # Crawling
│   │   ├── normalize_node.py   # Normalization & dedup
│   │   ├── translate_node.py   # LLM translation (EN→ZH)
│   │   ├── analyze_node.py     # LLM analysis (IOC/TTP/severity)
│   │   ├── report_node.py      # Report generation
│   │   └── finish_node.py      # Terminal node
│   ├── normalizer/             # Data normalization
│   │   ├── cleaner.py          # HTML sanitizer
│   │   ├── dedup.py            # Near-duplicate detection
│   │   └── extractor.py        # IOC regex extraction
│   ├── llm/                    # LLM integration
│   │   ├── chat_models.py      # DeepSeek chat model
│   │   └── prompts.py          # Prompt templates
│   ├── database/               # Persistence layer
│   │   ├── models.py           # SQLAlchemy ORM
│   │   ├── crud.py             # CRUD + FTS5 search
│   │   └── engine.py           # Async engine
│   ├── replay/                 # Replay testing framework
│   │   ├── orchestrator.py     # Test orchestrator
│   │   ├── store.py            # Recording store
│   │   └── interceptors/       # HTTP/LLM/FS interceptors
│   ├── webhooks/               # Feishu integration
│   │   └── feishu.py           # Card messages + briefing
│   ├── templates/              # Jinja2 SSR templates
│   └── static/                 # Static assets
├── new_frontend/               # Next.js 15 frontend
│   ├── app/                    # App Router pages
│   ├── components/             # UI components
│   └── lib/                    # Utilities
├── tests/                      # pytest suite
├── frontend-spec/              # Frontend design specs
├── data/                       # Runtime data (DB/logs/reports)
├── pyproject.toml              # Python project config
└── start_backend.bat           # Windows launcher
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Skip slow tests
uv run pytest -m "not slow"

# Specific test file
uv run pytest tests/test_api.py -v

# Coverage report
uv run pytest --cov=app --cov-report=html
```

### Tech Stack

| Layer | Technology |
|-------|------------|
| Web Framework | FastAPI 0.115+ (async) |
| LLM Orchestration | LangGraph 0.2+ (StateGraph DAG) |
| LLM Model | DeepSeek (OpenAI-compatible API) |
| Database | SQLite + SQLAlchemy 2.0 async + FTS5 |
| Task Scheduler | APScheduler (AsyncIOScheduler) |
| Crawler Engine | Scrapling + Playwright |
| Cache | diskcache |
| Frontend | Next.js 15 + React 19 + Tailwind CSS 4 |
| Charts | Recharts |
| UI Components | Radix UI + Lucide React |
| Testing | pytest + pytest-asyncio + freezegun |
| Notifications | Feishu (Lark) Webhook Cards |

### License

MIT License
