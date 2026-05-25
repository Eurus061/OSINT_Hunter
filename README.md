<div align="center">

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://www.langchain.com/langgraph)
[![Next.js](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

<div align="center">

# OSINT Hunter

**自动化威胁情报爬取与分析系统 | Automated Threat Intelligence System**

</div>

<div align="center" style="margin: 24px 0;">

<a href="#-中文文档"><img src="https://img.shields.io/badge/中文-简体中文-red?style=for-the-badge&logo=googletranslate&logoColor=white" alt="中文"></a>
<a href="#-english-documentation"><img src="https://img.shields.io/badge/English-English-blue?style=for-the-badge&logo=googletranslate&logoColor=white" alt="English"></a>
<a href="#-한국어-문서"><img src="https://img.shields.io/badge/한국어-한국어-purple?style=for-the-badge&logo=googletranslate&logoColor=white" alt="한국어"></a>
<a href="#-日本語ドキュメント"><img src="https://img.shields.io/badge/日本語-日本語-orange?style=for-the-badge&logo=googletranslate&logoColor=white" alt="日本語"></a>

</div>

---

<span id="-中文文档"></span>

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

<span id="-english-documentation"></span>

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

---

<span id="-한국어-문서"></span>

## 한국어 문서

### 개요

OSINT Hunter는 LangGraph 오케스트레이션 기반의 자동화된 위협 인텔리전스 수집, 정규화, 번역, 분석 및 보고 시스템입니다. 20개 이상의 위협 인텔리전스 소스에서 데이터를 수집하고, DeepSeek LLM을 활용하여 콘텐츠 분석 및 번역을 수행하며, 구조화된 인텔리전스 보고서를 생성하고 Feishu(Lark)를 통한 일일 브리핑 푸시 알림을 지원합니다.

### 주요 기능

- **멀티소스 통합**: NVD, CISA KEV, AlienVault OTX, ExploitDB, ThreatFox, URLScan, The Hacker News, Unit 42, Talos, FortiGuard 등 20개 이상의 인텔리전스 소스
- **LangGraph 파이프라인**: 6단계 DAG — 크롤링 → 정규화 → 번역 → 분석 → 보고서 생성
- **LLM 기반 분석**: DeepSeek를 통한 IOC 추출, 심각도 평가, 공격 유형 분류 및 영중 번역
- **스케줄 크롤링**: APScheduler를 통한 설정 가능한 크롤링 간격 및 크론 기반 일일 브리핑 전송
- **Feishu 통합**: 인터랙티브 카드 메시지와 함께 웹훅을 통한 자동 일일 브리핑 푸시
- **대시보드 & 시각화**: 인텔리전스 트렌드, 소스 분포 차트, 전체 텍스트 검색
- **재생 테스트 프레임워크**: 결정적 회귀 테스트를 위한 HTTP/LLM/파일시스템 인터셉터 내장
- **듀얼 모드 운영**: CLI 및 Web API 인터페이스

### 아키텍처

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

### 빠른 시작

#### 필수 조건

- Python 3.12+
- Node.js 18+ (프론트엔드)
- DeepSeek API Key

#### 1. 클론 및 설치

```bash
git clone https://github.com/Eurus061/OSINT_Hunter.git
cd OSINT_Hunter

# 백엔드
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install uv
uv pip install -e ".[dev]"

# 프론트엔드
cd new_frontend
npm install
cd ..
```

#### 2. 환경 변수 설정

```bash
cp .env.example .env
```

`.env` 예시:

```env
DEEPSEEK_API_KEY=sk-your-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DATABASE_URL=sqlite+aiosqlite:///data/osint.db
CRAWL_CONCURRENCY=5
CRAWL_PROXY=http://127.0.0.1:7890   # 선택: 제한된 네트워크용
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx  # 선택
DAILY_BRIEFING_TIME=09:00
```

#### 3. 서비스 시작

```bash
# 백엔드 API (포트 8000)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 프론트엔드 개발 서버 (포트 3000)
cd new_frontend && npm run dev

# CLI 모드 (단일 실행)
uv run python -m app.main --keywords "ransomware,APT29" --time-range 24h
```

#### 4. 페이지 접근

| 페이지 | URL |
|------|-----|
| 대시보드 | http://localhost:3000/dashboard |
| 인텔리전스 목록 | http://localhost:3000/intel |
| 스케줄 관리 | http://localhost:3000/schedules |
| 일일 브리핑 | http://localhost:3000/daily-briefing |
| API 문서 | http://localhost:8000/docs |

### CLI 사용법

```bash
# 기본 사용법
uv run python -m app.main --keywords "CVE,vulnerability,exploit" --time-range 7d

# 대상 유형 필터
uv run python -m app.main --keywords "ransomware" --target-type ioc

# 보고서 파일 저장
uv run python -m app.main --keywords "APT29" --output report.md
```

| 인수 | 설명 | 옵션 |
|------|------|------|
| `--keywords` | 검색 키워드 (쉼표 구분) | 필수 |
| `--time-range` | 시간 범위 | `24h` / `7d` / `30d` |
| `--target-type` | 인텔리전스 유형 | `ioc` / `ttp` / `event` / `all` |
| `--output` | 보고서 출력 경로 | 선택 |

### API 엔드포인트

#### 작업
| 메서드 | 엔드포인트 | 설명 |
|--------|----------|------|
| POST | `/api/v1/tasks` | 크롤링 작업 생성 |
| POST | `/api/v1/tasks/latest` | 최신 인텔리전스 원클릭 수집 |
| GET | `/api/v1/tasks/{id}` | 작업 상태 조회 |
| GET | `/api/v1/tasks` | 작업 목록 |
| POST | `/api/v1/tasks/{id}/retry` | 실패한 작업 재시도 |

#### 인텔리전스
| 메서드 | 엔드포인트 | 설명 |
|--------|----------|------|
| GET | `/api/v1/intel` | 인텔리전스 목록 (검색/필터) |
| GET | `/api/v1/intel/{id}` | 인텔리전스 상세 (IOC 포함) |

#### 통계
| 메서드 | 엔드포인트 | 설명 |
|--------|----------|------|
| GET | `/api/v1/stats` | 전체 통계 |
| GET | `/api/v1/stats/trend` | 트렌드 데이터 (N일) |
| GET | `/api/v1/stats/sources` | 소스 분포 |

#### 스케줄
| 메서드 | 엔드포인트 | 설명 |
|--------|----------|------|
| GET/POST | `/api/v1/schedules/crawl` | 크롤링 스케줄 CRUD |
| PUT/DELETE | `/api/v1/schedules/crawl/{id}` | 크롤링 스케줄 수정/삭제 |
| POST | `/api/v1/schedules/crawl/{id}/run` | 스케줄 수동 실행 |
| GET/POST | `/api/v1/schedules/briefing` | 브리핑 스케줄 CRUD |

#### 시스템
| 메서드 | 엔드포인트 | 설명 |
|--------|----------|------|
| GET | `/health` | 상태 확인 (DB/LLM/소스) |
| GET | `/api/v1/daily-briefing` | 일일 브리핑 조회 |
| POST | `/api/v1/daily-briefing/send` | 수동 브리핑 전송 |

### 인텔리전스 소스

| 소스 | 유형 | 설명 |
|------|------|------|
| NVD (NIST) | 취약점 DB | 미국 국가 취약점 데이터베이스 |
| CISA KEV | 취약점 DB | 알려진 악용 취약점 카탈로그 |
| AlienVault OTX | 위협 인텔 | 오픈 위협 인텔리전스 커뮤니티 |
| ExploitDB | 익스플로잇 DB | 익스플로잇 데이터베이스 |
| ThreatFox | IOC | 악성코드 IOC 플랫폼 |
| URLScan | 위협 인텔 | URL 스캐너 |
| The Hacker News | 뉴스 | 보안 뉴스 |
| BleepingComputer | 뉴스 | 기술 및 보안 뉴스 |
| Unit 42 | 블로그 | Palo Alto Networks 리서치 |
| Talos Intelligence | 블로그 | Cisco 위협 리서치 |
| FortiGuard PSIRT | 권고문 | Fortinet 보안 권고 |
| Cisco Security RSS | 권고문 | Cisco 보안 권고 |
| MSRC | 권고문 | Microsoft 보안 대응 센터 |
| GitHub Security | 권고문 | GitHub 보안 권고 |
| AnQuanKe RSS | 뉴스 | 중국 보안 뉴스 |
| FreeBuf RSS | 뉴스 | 중국 보안 미디어 |
| SiHou RSS | 뉴스 | 중국 보안 미디어 |
| NSFOCUS RSS | 권고문 | 중국 보안 벤더 |
| CircleID | 블로그 | 인터넷 인프라 |
| HackRead | 뉴스 | 보안 뉴스 미디어 |
| Recorded Future | 블로그 | 위협 인텔리전스 벤더 |

### 프로젝트 구조

```
osint-hunter-lc/
├── app/                        # 백엔드 코어
│   ├── main.py                 # FastAPI 진입점 + CLI
│   ├── config.py               # 설정 (pydantic-settings)
│   ├── graph.py                # LangGraph DAG 오케스트레이션
│   ├── state.py                # AgentState 타입 정의
│   ├── scheduler.py            # APScheduler 작업
│   ├── collector/              # 인텔리전스 수집 엔진
│   │   ├── engine.py           # Scrapling 동시성 페처
│   │   ├── base.py             # 수집기 기본 클래스
│   │   └── sources/            # 20개 이상의 소스 어댑터
│   ├── nodes/                  # LangGraph 파이프라인 노드
│   │   ├── crawl_node.py       # 크롤링
│   │   ├── normalize_node.py   # 정규화 및 중복 제거
│   │   ├── translate_node.py   # LLM 번역 (EN→ZH)
│   │   ├── analyze_node.py     # LLM 분석 (IOC/TTP/심각도)
│   │   ├── report_node.py      # 보고서 생성
│   │   └── finish_node.py      # 종료 노드
│   ├── normalizer/             # 데이터 정규화
│   │   ├── cleaner.py          # HTML 정제
│   │   ├── dedup.py            # 유사 중복 감지
│   │   └── extractor.py        # IOC 정규식 추출
│   ├── llm/                    # LLM 통합
│   │   ├── chat_models.py      # DeepSeek 채팅 모델
│   │   └── prompts.py          # 프롬프트 템플릿
│   ├── database/               # 영속성 레이어
│   │   ├── models.py           # SQLAlchemy ORM
│   │   ├── crud.py             # CRUD + FTS5 검색
│   │   └── engine.py           # 비동기 엔진
│   ├── replay/                 # 재생 테스트 프레임워크
│   │   ├── orchestrator.py     # 테스트 오케스트레이터
│   │   ├── store.py            # 레코딩 저장소
│   │   └── interceptors/       # HTTP/LLM/FS 인터셉터
│   ├── webhooks/               # Feishu 통합
│   │   └── feishu.py           # 카드 메시지 + 브리핑
│   ├── templates/              # Jinja2 SSR 템플릿
│   └── static/                 # 정적 자산
├── new_frontend/               # Next.js 15 프론트엔드
│   ├── app/                    # App Router 페이지
│   ├── components/             # UI 컴포넌트
│   └── lib/                    # 유틸리티
├── tests/                      # pytest 스위트
├── frontend-spec/              # 프론트엔드 설계 명세
├── data/                       # 런타임 데이터 (DB/로그/보고서)
├── pyproject.toml              # Python 프로젝트 설정
└── start_backend.bat           # Windows 런처
```

### 테스트 실행

```bash
# 전체 테스트 실행
uv run pytest

# 느린 테스트 건너뛰기
uv run pytest -m "not slow"

# 특정 테스트 파일
uv run pytest tests/test_api.py -v

# 커버리지 리포트
uv run pytest --cov=app --cov-report=html
```

### 기술 스택

| 계층 | 기술 |
|------|------|
| 웹 프레임워크 | FastAPI 0.115+ (async) |
| LLM 오케스트레이션 | LangGraph 0.2+ (StateGraph DAG) |
| LLM 모델 | DeepSeek (OpenAI 호환 API) |
| 데이터베이스 | SQLite + SQLAlchemy 2.0 async + FTS5 |
| 작업 스케줄러 | APScheduler (AsyncIOScheduler) |
| 크롤러 엔진 | Scrapling + Playwright |
| 캐시 | diskcache |
| 프론트엔드 | Next.js 15 + React 19 + Tailwind CSS 4 |
| 차트 | Recharts |
| UI 컴포넌트 | Radix UI + Lucide React |
| 테스트 | pytest + pytest-asyncio + freezegun |
| 알림 | Feishu (Lark) Webhook Cards |

### 라이선스

MIT License

---

<span id="-日本語ドキュメント"></span>

## 日本語ドキュメント

### 概要

OSINT Hunterは、LangGraphオーケストレーションを活用した自動脅威インテリジェンス収集・正規化・翻訳・分析・レポートシステムです。20以上の脅威インテリジェンスソースからデータを収集し、DeepSeek LLMによるコンテンツ分析と翻訳を実行し、構造化されたインテリジェンスレポートを生成し、Feishu（Lark）での日次ブリーフィングプッシュ通知をサポートします。

### 主な機能

- **マルチソース統合**: NVD、CISA KEV、AlienVault OTX、ExploitDB、ThreatFox、URLScan、The Hacker News、Unit 42、Talos、FortiGuardなど20以上のインテリジェンスソース
- **LangGraphパイプライン**: 6段階DAG — クロール → 正規化 → 翻訳 → 分析 → レポート生成
- **LLM駆動分析**: DeepSeekによるIOC抽出、重大度評価、攻撃タイプ分類、および英中翻訳
- **スケジュールクローリング**: 設定可能な間隔とcronベースの日次ブリーフィング配信を行うAPScheduler
- **Feishu統合**: インタラクティブなカードメッセージ付きWebhookによる自動日次ブリーフィングプッシュ
- **ダッシュボードと可視化**: インテリジェンストレンド、ソース分布チャート、全文検索
- **リプレイテストフレームワーク**: 決定論的回帰テストのためのHTTP/LLM/ファイルシステムインターセプター内蔵
- **デュアルモード操作**: CLIおよびWeb APIインターフェース

### アーキテクチャ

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

### クイックスタート

#### 前提条件

- Python 3.12+
- Node.js 18+（フロントエンド）
- DeepSeek APIキー

#### 1. クローンとインストール

```bash
git clone https://github.com/Eurus061/OSINT_Hunter.git
cd OSINT_Hunter

# バックエンド
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install uv
uv pip install -e ".[dev]"

# フロントエンド
cd new_frontend
npm install
cd ..
```

#### 2. 環境変数の設定

```bash
cp .env.example .env
```

`.env`の例:

```env
DEEPSEEK_API_KEY=sk-your-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DATABASE_URL=sqlite+aiosqlite:///data/osint.db
CRAWL_CONCURRENCY=5
CRAWL_PROXY=http://127.0.0.1:7890   # オプション: 制限されたネットワーク用
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx  # オプション
DAILY_BRIEFING_TIME=09:00
```

#### 3. サービスの起動

```bash
# バックエンドAPI（ポート8000）
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# フロントエンド開発サーバー（ポート3000）
cd new_frontend && npm run dev

# CLIモード（単一実行）
uv run python -m app.main --keywords "ransomware,APT29" --time-range 24h
```

#### 4. ページアクセス

| ページ | URL |
|------|-----|
| ダッシュボード | http://localhost:3000/dashboard |
| インテリジェンス一覧 | http://localhost:3000/intel |
| スケジュール管理 | http://localhost:3000/schedules |
| 日次ブリーフィング | http://localhost:3000/daily-briefing |
| APIドキュメント | http://localhost:8000/docs |

### CLIの使用法

```bash
# 基本的な使用法
uv run python -m app.main --keywords "CVE,vulnerability,exploit" --time-range 7d

# ターゲットタイプでフィルタ
uv run python -m app.main --keywords "ransomware" --target-type ioc

# レポートをファイルに保存
uv run python -m app.main --keywords "APT29" --output report.md
```

| 引数 | 説明 | オプション |
|------|------|------|
| `--keywords` | 検索キーワード（カンマ区切り） | 必須 |
| `--time-range` | 時間範囲 | `24h` / `7d` / `30d` |
| `--target-type` | インテリジェンスタイプ | `ioc` / `ttp` / `event` / `all` |
| `--output` | レポート出力パス | オプション |

### APIエンドポイント

#### タスク
| メソッド | エンドポイント | 説明 |
|--------|----------|------|
| POST | `/api/v1/tasks` | クロールタスク作成 |
| POST | `/api/v1/tasks/latest` | 最新インテリジェンスのワンクリック取得 |
| GET | `/api/v1/tasks/{id}` | タスク状態の取得 |
| GET | `/api/v1/tasks` | タスク一覧 |
| POST | `/api/v1/tasks/{id}/retry` | 失敗タスクの再試行 |

#### インテリジェンス
| メソッド | エンドポイント | 説明 |
|--------|----------|------|
| GET | `/api/v1/intel` | インテリジェンス一覧（検索/フィルタ） |
| GET | `/api/v1/intel/{id}` | インテリジェンス詳細（IOC含む） |

#### 統計
| メソッド | エンドポイント | 説明 |
|--------|----------|------|
| GET | `/api/v1/stats` | 全体統計 |
| GET | `/api/v1/stats/trend` | トレンドデータ（N日間） |
| GET | `/api/v1/stats/sources` | ソース分布 |

#### スケジュール
| メソッド | エンドポイント | 説明 |
|--------|----------|------|
| GET/POST | `/api/v1/schedules/crawl` | クロールスケジュールCRUD |
| PUT/DELETE | `/api/v1/schedules/crawl/{id}` | クロールスケジュール更新/削除 |
| POST | `/api/v1/schedules/crawl/{id}/run` | 手動スケジュール実行 |
| GET/POST | `/api/v1/schedules/briefing` | ブリーフィングスケジュールCRUD |

#### システム
| メソッド | エンドポイント | 説明 |
|--------|----------|------|
| GET | `/health` | ヘルスチェック（DB/LLM/ソース状態） |
| GET | `/api/v1/daily-briefing` | 日次ブリーフィング取得 |
| POST | `/api/v1/daily-briefing/send` | 手動ブリーフィング送信 |

### インテリジェンスソース

| ソース | タイプ | 説明 |
|------|------|------|
| NVD (NIST) | 脆弱性DB | 米国国家脆弱性データベース |
| CISA KEV | 脆弱性DB | 既知の悪用脆弱性カタログ |
| AlienVault OTX | 脅威インテリジェンス | オープン脅威インテリジェンスコミュニティ |
| ExploitDB | エクスプロイトDB | エクスプロイトデータベース |
| ThreatFox | IOC | マルウェアIOCプラットフォーム |
| URLScan | 脅威インテリジェンス | URLスキャナー |
| The Hacker News | ニュース | セキュリティニュース |
| BleepingComputer | ニュース | 技術・セキュリティニュース |
| Unit 42 | ブログ | Palo Alto Networksリサーチ |
| Talos Intelligence | ブログ | Cisco脅威リサーチ |
| FortiGuard PSIRT | アドバイザリ | Fortinetセキュリティアドバイザリ |
| Cisco Security RSS | アドバイザリ | Ciscoセキュリティアドバイザリ |
| MSRC | アドバイザリ | Microsoftセキュリティレスポンスセンター |
| GitHub Security | アドバイザリ | GitHubセキュリティアドバイザリ |
| AnQuanKe RSS | ニュース | 中国セキュリティニュース |
| FreeBuf RSS | ニュース | 中国セキュリティメディア |
| SiHou RSS | ニュース | 中国セキュリティメディア |
| NSFOCUS RSS | アドバイザリ | 中国セキュリティベンダー |
| CircleID | ブログ | インターネットインフラ |
| HackRead | ニュース | セキュリティニュースメディア |
| Recorded Future | ブログ | 脅威インテリジェンスベンダー |

### プロジェクト構造

```
osint-hunter-lc/
├── app/                        # バックエンドコア
│   ├── main.py                 # FastAPIエントリ + CLI
│   ├── config.py               # 設定（pydantic-settings）
│   ├── graph.py                # LangGraph DAGオーケストレーション
│   ├── state.py                # AgentState型定義
│   ├── scheduler.py            # APSchedulerジョブ
│   ├── collector/              # インテリジェンス収集エンジン
│   │   ├── engine.py           # Scrapling並行フェッチャー
│   │   ├── base.py             # コレクターベースクラス
│   │   └── sources/            # 20以上のソースアダプター
│   ├── nodes/                  # LangGraphパイプラインノード
│   │   ├── crawl_node.py       # クローリング
│   │   ├── normalize_node.py   # 正規化・重複排除
│   │   ├── translate_node.py   # LLM翻訳（EN→ZH）
│   │   ├── analyze_node.py     # LLM分析（IOC/TTP/重大度）
│   │   ├── report_node.py      # レポート生成
│   │   └── finish_node.py      # 終端ノード
│   ├── normalizer/             # データ正規化
│   │   ├── cleaner.py          # HTMLサニタイザー
│   │   ├── dedup.py            # 類似重複検出
│   │   └── extractor.py        # IOC正規表現抽出
│   ├── llm/                    # LLM統合
│   │   ├── chat_models.py      # DeepSeekチャットモデル
│   │   └── prompts.py          # プロンプトテンプレート
│   ├── database/               # 永続化レイヤー
│   │   ├── models.py           # SQLAlchemy ORM
│   │   ├── crud.py             # CRUD + FTS5検索
│   │   └── engine.py           # 非同期エンジン
│   ├── replay/                 # リプレイテストフレームワーク
│   │   ├── orchestrator.py     # テストオーケストレーター
│   │   ├── store.py            # 記録ストア
│   │   └── interceptors/       # HTTP/LLM/FSインターセプター
│   ├── webhooks/               # Feishu統合
│   │   └── feishu.py           # カードメッセージ + ブリーフィング
│   ├── templates/              # Jinja2 SSRテンプレート
│   └── static/                 # 静的アセット
├── new_frontend/               # Next.js 15フロントエンド
│   ├── app/                    # App Routerページ
│   ├── components/             # UIコンポーネント
│   └── lib/                    # ユーティリティ
├── tests/                      # pytestスイート
├── frontend-spec/              # フロントエンド設計仕様
├── data/                       # ランタイムデータ（DB/ログ/レポート）
├── pyproject.toml              # Pythonプロジェクト設定
└── start_backend.bat           # Windowsランチャー
```

### テストの実行

```bash
# 全テスト実行
uv run pytest

# 遅いテストをスキップ
uv run pytest -m "not slow"

# 特定のテストファイル
uv run pytest tests/test_api.py -v

# カバレッジレポート
uv run pytest --cov=app --cov-report=html
```

### 技術スタック

| レイヤー | 技術 |
|------|------|
| Webフレームワーク | FastAPI 0.115+ (async) |
| LLMオーケストレーション | LangGraph 0.2+ (StateGraph DAG) |
| LLMモデル | DeepSeek (OpenAI互換API) |
| データベース | SQLite + SQLAlchemy 2.0 async + FTS5 |
| タスクスケジューラ | APScheduler (AsyncIOScheduler) |
| クローラーエンジン | Scrapling + Playwright |
| キャッシュ | diskcache |
| フロントエンド | Next.js 15 + React 19 + Tailwind CSS 4 |
| チャート | Recharts |
| UIコンポーネント | Radix UI + Lucide React |
| テスト | pytest + pytest-asyncio + freezegun |
| 通知 | Feishu (Lark) Webhook Cards |

### ライセンス

MIT License
