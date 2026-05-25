# OSINT Hunter — Complete API Specification

**Base URL:** `http://localhost:8000`
**Content-Type:** `application/json` for all POST/PUT requests
**Authentication:** None (internal tool — no auth required)

---

## 1. Health Check

### `GET /health`

Returns component health status.

**Response:**
```json
{
  "status": "ok",              // "ok" | "degraded"
  "database": "ok",            // "ok" | "error"
  "llm_api": "ok",             // "ok" | "error"
  "sources": {
    "alienvault_otx": true,
    "github_security": true,
    "urlscan": false,
    "cisa_kev": true,
    "threatfox": true,
    "nvd": true,
    "exploitdb": true,
    "freebuf_rss": true,
    "anquanke_rss": true,
    "nsfocus_rss": false,
    "sihou_rss": true
  },
  "version": "1.1.0"
}
```

---

## 2. Tasks

### `POST /api/v1/tasks` — Create crawl task

**Request Body:**
```json
{
  "keywords": ["ransomware", "APT29"],
  "time_range": "24h",        // "24h" | "7d" | "30d"
  "target_type": "all"        // "ioc" | "ttp" | "event" | "all"
}
```

**Response (200):**
```json
{
  "task_id": "uuid-string",
  "status": "running",
  "message": "任务已提交",
  "watch_url": "/api/v1/tasks/uuid-string"
}
```

### `GET /api/v1/tasks/{task_id}` — Get task status

**Response:**
```json
{
  "task_id": "uuid-string",
  "name": "爬取: ransomware,APT29",
  "status": "running",         // "pending" | "running" | "completed" | "failed"
  "total_items": 45,
  "new_items": 12,
  "error": null,
  "created_at": "2026-05-18 10:30:00+00:00",
  "finished_at": null
}
```

### `GET /api/v1/tasks` — List recent tasks

**Query params:** `limit` (default 20)

**Response:** Array of task objects (same shape as single task).

---

## 3. Intelligence Items

### `GET /api/v1/intel` — List intelligence items

**Query params:**
- `limit` (int, default 50, max 200)
- `severity` (string, optional) — "critical" | "high" | "medium" | "low" | "unknown"
- `source` (string, optional) — e.g. "alienvault_otx", "nvd", "freebuf_rss"
- `search` (string, optional) — FTS5 full-text search query

**Response:**
```json
[
  {
    "id": "uuid-string",
    "uid": "sha256-hash",
    "title": "CVE-2026-1234: Remote Code Execution in Apache Struts",
    "summary": "A critical vulnerability has been discovered...",
    "source_name": "nvd",
    "source_url": "https://nvd.nist.gov/...",
    "severity": "critical",
    "confidence": "high",
    "attack_type": "rce",
    "published_at": "2026-05-17 00:00:00+00:00",
    "created_at": "2026-05-18 10:35:00+00:00"
  }
]
```

### `GET /api/v1/intel/{intel_id}` — Get single intelligence item detail

**Response:**
```json
{
  "id": "uuid-string",
  "uid": "sha256-hash",
  "title": "CVE-2026-1234: Remote Code Execution in Apache Struts",
  "summary": "A critical vulnerability has been discovered...",
  "content": "Full original content in English...",
  "content_zh": "完整的翻译后中文内容...",
  "source_name": "nvd",
  "source_url": "https://nvd.nist.gov/...",
  "severity": "critical",
  "confidence": "high",
  "attack_type": "rce",
  "iocs": [
    {
      "type": "ip",
      "value": "192.168.1.100",
      "context": "C2 server IP"
    },
    {
      "type": "domain",
      "value": "malware.example.com",
      "context": "Phishing domain"
    },
    {
      "type": "url",
      "value": "https://evil.com/payload",
      "context": "Exploit delivery URL"
    },
    {
      "type": "hash_md5",
      "value": "d41d8cd98f00b204e9800998ecf8427e",
      "context": "Malware sample hash"
    },
    {
      "type": "hash_sha256",
      "value": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "context": "Malware sample"
    },
    {
      "type": "email",
      "value": "phish@evil.com",
      "context": "Sender email"
    },
    {
      "type": "cve",
      "value": "CVE-2026-1234",
      "context": "Exploited vulnerability"
    }
  ],
  "published_at": "2026-05-17 00:00:00+00:00",
  "created_at": "2026-05-18 10:35:00+00:00"
}
```

**IOC Types:** `ip` | `domain` | `url` | `hash_md5` | `hash_sha1` | `hash_sha256` | `email` | `cve`

**Severity Levels:** `critical` | `high` | `medium` | `low` | `unknown`

**Confidence Levels:** `high` | `medium` | `low`

---

## 4. Statistics

### `GET /api/v1/stats` — Overall statistics

**Response:**
```json
{
  "total_intel": 1523,
  "total_iocs": 4821,
  "total_sources": 7,
  "today_new": 34,
  "critical_count": 12,
  "high_count": 89,
  "medium_count": 456,
  "low_count": 230
}
```

### `GET /api/v1/stats/trend` — N-day trend data

**Query params:** `days` (int, default 7)

**Response:**
```json
[
  {"date": "2026-05-12", "count": 45},
  {"date": "2026-05-13", "count": 52},
  {"date": "2026-05-14", "count": 38},
  {"date": "2026-05-15", "count": 61},
  {"date": "2026-05-16", "count": 43},
  {"date": "2026-05-17", "count": 55},
  {"date": "2026-05-18", "count": 34}
]
```

### `GET /api/v1/stats/sources` — Source distribution

**Response:**
```json
[
  {"source": "nvd", "count": 320},
  {"source": "cisa_kev", "count": 180},
  {"source": "freebuf_rss", "count": 150},
  {"source": "alienvault_otx", "count": 140},
  {"source": "threatfox", "count": 120},
  {"source": "exploitdb", "count": 95},
  {"source": "github_security", "count": 88}
]
```

---

## 5. Daily Briefing

### `GET /api/v1/daily-briefing` — Get daily briefing data

**Query params:** `date` (string, optional, format "YYYY-MM-DD", defaults to today UTC)

**Response:**
```json
{
  "date": "2026-05-18",
  "data": {
    "total_intel": 34,
    "critical_count": 2,
    "high_count": 8,
    "source_distribution": [{"source": "nvd", "count": 10}, ...],
    "top_iocs": [
      {"type": "cve", "value": "CVE-2026-1234", "context": "Exploited in wild"},
      {"type": "ip", "value": "45.33.32.156", "context": "C2 server"}
    ],
    "items": [
      {
        "id": "uuid",
        "title": "...",
        "severity": "critical",
        "source_name": "nvd",
        "summary": "..."
      }
    ]
  },
  "briefing_html": "<h2>威胁情报日报 2026-05-18</h2>..."
}
```

### `POST /api/v1/daily-briefing/send` — Send briefing to Feishu

**Request Body:**
```json
{
  "date": "2026-05-18"
}
```
(`date` optional, defaults to today)

**Response (200):**
```json
{
  "success": true,
  "message": "日报已推送至飞书"
}
```

**Response (400):**
```json
{
  "detail": "推送失败: Feishu webhook 未配置"
}
```

---

## 6. Crawl Schedules CRUD

### `GET /api/v1/schedules/crawl` — List all crawl schedules

**Response:**
```json
[
  {
    "id": "uuid-string",
    "name": "勒索软件监控",
    "enabled": true,
    "keywords": ["ransomware", "lockbit", "blackcat"],
    "time_range": "6h",
    "target_type": "all",
    "interval_minutes": 120,
    "sources": ["alienvault_otx", "nvd", "cisa_kev"],
    "last_run_at": "2026-05-18 08:00:00+00:00",
    "last_new_items": 5,
    "created_at": "2026-05-01 00:00:00+00:00"
  }
]
```

**Note:** `sources` is `null` when all sources are used.

### `POST /api/v1/schedules/crawl` — Create crawl schedule

**Request Body:**
```json
{
  "name": "勒索软件监控",
  "enabled": true,
  "keywords": ["ransomware", "lockbit"],
  "time_range": "6h",
  "target_type": "all",
  "interval_minutes": 120,
  "sources": ["alienvault_otx", "nvd"]
}
```

Field constraints:
- `name`: 1-128 chars
- `keywords`: array of strings, min 1, max 20
- `time_range`: "24h" | "7d" | "30d" | "6h"
- `target_type`: "ioc" | "ttp" | "event" | "all"
- `interval_minutes`: 10-1440
- `sources`: optional array of source name strings

### `PUT /api/v1/schedules/crawl/{schedule_id}` — Update crawl schedule

**Request Body:** Same fields as create, but ALL optional (only include what changed).

### `DELETE /api/v1/schedules/crawl/{schedule_id}` — Delete crawl schedule

**Response:**
```json
{"message": "爬取调度已删除"}
```

### `POST /api/v1/schedules/crawl/{schedule_id}/run` — Trigger crawl now

**Response:**
```json
{
  "task_id": "uuid-string",
  "status": "running",
  "message": "已触发调度: 勒索软件监控"
}
```

---

## 7. Briefing Schedules CRUD

### `GET /api/v1/schedules/briefing` — List all briefing push schedules

### `POST /api/v1/schedules/briefing` — Create briefing schedule

**Request Body:**
```json
{
  "name": "每日早报推送",
  "enabled": true,
  "push_time": "09:00",
  "feishu_webhook_url": "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
}
```

Field constraints:
- `push_time`: "HH:MM" format, 00:00-23:59
- `feishu_webhook_url`: optional string

### `PUT /api/v1/schedules/briefing/{schedule_id}` — Update briefing schedule

### `DELETE /api/v1/schedules/briefing/{schedule_id}` — Delete briefing schedule

### `POST /api/v1/schedules/briefing/{schedule_id}/send` — Send briefing now

---

## 8. Error Responses

### 404
```json
{"detail": "情报不存在"}
```

### 400 (validation)
```json
{"detail": "推送失败: 未配置飞书 Webhook URL"}
```

### 422 (Pydantic validation)
```json
{
  "detail": [
    {
      "loc": ["body", "keywords"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```
