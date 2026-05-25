# OSINT Hunter — Project Specification for Frontend

## What is OSINT Hunter?

OSINT Hunter is an automated threat intelligence collection, normalization, analysis, and reporting system. It crawls 7+ threat intelligence sources (AlienVault OTX, GitHub Advisory, urlscan.io, CISA KEV, ThreatFox, NVD, ExploitDB, and multiple Chinese security RSS feeds), normalizes and deduplicates the data, translates English content to Chinese via LLM (DeepSeek), analyzes it for IOCs/TTPs/severity, and generates daily briefing reports pushed to Feishu (Lark).

## Tech Stack

| Layer | Technology |
|---|---|
| Backend Framework | FastAPI (Python 3.12+, async) |
| LLM Orchestration | LangGraph (StateGraph based DAG pipeline) |
| LLM Model | DeepSeek (via OpenAI-compatible API) |
| Database | SQLite + SQLAlchemy 2.0 async + FTS5 full-text search |
| Task Scheduling | APScheduler (AsyncIOScheduler) |
| Browser Automation | Playwright (Chromium headless) |
| Notification | Feishu (Lark) Webhook card messages |
| Template Engine | Jinja2 (server-side rendering — TO BE REPLACED by your SPA) |

## Architecture (4 Layers)

```
API Layer (FastAPI REST + Pages)
  → Orchestration Layer (LangGraph StateGraph + APScheduler)
    → Intelligence Pipeline (5-stage: Collect → Normalize → Translate → Analyze → Report)
      → Infrastructure Layer (SQLite, Playwright, DeepSeek API, Feishu Webhook)
```

## Backend Runtime

- Server: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- Health check: `GET /health`
- API prefix: `/api/v1/`
- Page routes serve HTML via Jinja2 — **these are what you're replacing**

## Frontend Requirements Summary

Build a **standalone Single Page Application (SPA)** that runs alongside the existing FastAPI backend. The backend stays unchanged — you consume its JSON REST API endpoints only.

### Technology Choices (Your Decision)
- Framework: React, Vue, or Svelte — pick the one you're best at
- Build tool: Vite recommended
- CSS: Tailwind CSS recommended (matches the design system colors/tokens)
- Data fetching: fetch/axios + React Query / SWR / TanStack Query
- State management: lightweight (context + hooks or Pinia)
- Routing: react-router-dom / vue-router / svelte-kit routing
