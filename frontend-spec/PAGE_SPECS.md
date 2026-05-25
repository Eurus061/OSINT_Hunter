# OSINT Hunter — Page Specifications

Every page follows the same layout shell:

```
┌──────────────────────────────────────────────┐
│  Logo  │  Nav Links  │        │  Status dot  │  ← Sticky top bar (64px)
├────────┴─────────────┴────────┴──────────────┤
│                                              │
│              Page Content                     │
│                                              │
└──────────────────────────────────────────────┘
```

**Navigation items:**
1. 仪表盘 (Dashboard) — `/`
2. 情报列表 (Intel List) — `/intel`
3. 日报 (Daily Briefing) — `/briefing`
4. 调度管理 (Schedules) — `/schedules`

---

## PAGE 1: Dashboard `/`

**Purpose:** Landing page showing system overview at a glance.

### Layout (top to bottom)

**1a. Stats Row** — 4 stat cards in a horizontal row

| Card | Label | Value Source |
|---|---|---|
| 情报总数 (Total Intel) | `total_intel` | `GET /api/v1/stats` |
| IOC 总数 (Total IOCs) | `total_iocs` | `GET /api/v1/stats` |
| 今日新增 (New Today) | `today_new` | `GET /api/v1/stats` |
| 情报源数量 (Sources) | `total_sources` | `GET /api/v1/stats` |

Each card: icon + label (small muted text) + large number + optional trend arrow.

**1b. Severity Distribution** — 4 mini cards or a donut chart

Show `critical_count`, `high_count`, `medium_count`, `low_count` from stats.

**1c. 7-Day Trend Chart** — Line/bar chart

Data from `GET /api/v1/stats/trend?days=7`. X = date, Y = count.

**1d. Source Distribution** — Pie chart or horizontal bar chart

Data from `GET /api/v1/stats/sources`. Show top 7 sources with counts.

**1e. Recent Intelligence** — Table (last 10 items)

Data from `GET /api/v1/intel?limit=10`.

Columns: Title (linked to detail), Severity (colored badge), Source, Published At.

**1f. Quick Actions** — Two buttons floating or in a row:
- "新建爬取任务" → opens a modal to create a task (`POST /api/v1/tasks`)
- "查看日报" → links to `/briefing`

### Create Task Modal
- Keywords input (tags / comma-separated)
- Time range select: 24h / 7d / 30d
- Target type select: all / ioc / ttp / event
- Submit button → calls `POST /api/v1/tasks`, shows task_id and status

---

## PAGE 2: Intel List `/intel`

**Purpose:** Search, filter, and browse all collected intelligence items.

### Layout

**2a. Search & Filter Bar** (sticky top of content area)
- Full-text search input (calls `GET /api/v1/intel?search=...`)
- Severity filter dropdown: All / Critical / High / Medium / Low
- Source filter dropdown: populated from available sources
- Search triggers on Enter or button click; filters trigger on change

**2b. Results count** — "找到 N 条结果"

**2c. Intelligence Table/Cards**

Each row/card shows:
- Title (clickable → `/intel/:id`)
- Severity badge (color-coded: critical=red, high=orange, medium=yellow, low=green, unknown=gray)
- Source name
- Attack type (if present, as a small tag)
- Published date
- Summary (truncated to 2 lines)

**2d. Pagination** — Page numbers, Previous/Next buttons
Query params: `page`, `limit` (default 20)

Client-side pagination: fetch up to 200 items, then paginate locally.
- `total_pages = max(1, ceil(total / limit))`

---

## PAGE 3: Intel Detail `/intel/:id`

**Purpose:** Full detail view of a single intelligence item.

### Layout

**3a. Header**
- Severity badge (large, colored)
- Title (h1)
- Source name + link to source URL
- Published date + collected date

**3b. Tab Bar** — 3 tabs switching content below:

| Tab | Content |
|---|---|
| 翻译 (Translated) | `content_zh` — the Chinese translation |
| 原文 (Original) | `content` — the original English/language text |
| 分析 (Analysis) | Structured analysis info |

**3c. Analysis Tab Content**
- Attack type (if present)
- Confidence level badge
- Summary text

**3d. IOC List** — Card/table below the tabs
Columns: Type (with icon), Value (monospace, copyable), Context
Group by IOC type if possible.

IOC type icons/colors:
- `ip` → blue, `domain` → purple, `url` → green, `hash_*` → orange, `email` → gray, `cve` → red

**3e. Back button** → returns to intel list with preserved search/filter state

---

## PAGE 4: Daily Briefing `/briefing`

**Purpose:** View and push daily briefing reports.

### Layout

**4a. Date Picker** — Input type=date, defaults to today. Changing date fetches new data.

**4b. Briefing Stats Bar** (for selected date)
- Total items, Critical count, High count, Top IOC types

**4c. Briefing Content** — Rendered HTML

The API returns `briefing_html` (pre-rendered HTML from backend). Display this in a card/container.

Alternative: if the HTML is too basic, parse `data` field and render your own layout:
- Section: Critical vulnerabilities
- Section: High severity items
- Section: Source distribution
- Section: Key IOCs

**4d. Push to Feishu Button** — calls `POST /api/v1/daily-briefing/send`

Show success/error toast after push. Show Feishu webhook configuration status.

---

## PAGE 5: Schedules `/schedules`

**Purpose:** Manage crawl schedules and briefing push schedules.

### Layout — Split into two sections (tabs or side-by-side cards)

**5a. Crawl Schedules Section**

- Table listing all crawl schedules
- Columns: Name, Enabled (toggle), Keywords (tags), Interval, Last Run, Last New Items, Actions
- Actions: Edit (opens modal), Delete (confirm dialog), Run Now (triggers crawl)
- "新建爬取调度" button → opens create/edit modal

**Crawl Schedule Form Modal fields:**
- Name (text input, required)
- Enabled (toggle)
- Keywords (tag input, required)
- Time Range (select: 6h/24h/7d/30d)
- Target Type (select: all/ioc/ttp/event)
- Interval (number input, minutes, 10-1440)
- Sources (multi-select checkboxes or tag select, optional = all sources)

**5b. Briefing Schedules Section**

- Table listing all briefing schedules
- Columns: Name, Enabled (toggle), Push Time, Feishu Webhook (masked), Last Sent, Actions
- Actions: Edit (modal), Delete, Send Now
- "新建推送调度" button → opens modal

**Briefing Schedule Form Modal fields:**
- Name (text input, required)
- Enabled (toggle)
- Push Time (time input, HH:MM format)
- Feishu Webhook URL (text input, optional — uses default from config if empty)

### Schedule API summary:

| Operation | Crawl | Briefing |
|---|---|---|
| List | `GET /api/v1/schedules/crawl` | `GET /api/v1/schedules/briefing` |
| Create | `POST /api/v1/schedules/crawl` | `POST /api/v1/schedules/briefing` |
| Update | `PUT /api/v1/schedules/crawl/{id}` | `PUT /api/v1/schedules/briefing/{id}` |
| Delete | `DELETE /api/v1/schedules/crawl/{id}` | `DELETE /api/v1/schedules/briefing/{id}` |
| Run/Send | `POST /api/v1/schedules/crawl/{id}/run` | `POST /api/v1/schedules/briefing/{id}/send` |

---

## PAGE 6: Health Status (can be a small section in Dashboard footer or nav bar indicator)

### `GET /health`

Show a small status indicator in the nav bar:
- Green dot + "系统正常" when `status == "ok"`
- Yellow dot + "部分降级" when `status == "degraded"`

Clicking expands to show individual component status (database, LLM, each source).

---

## UI Behavior Requirements

1. **Loading states:** Show skeleton/spinner while API calls are in flight
2. **Error states:** Show error message with retry button when API calls fail
3. **Empty states:** Show friendly empty state illustration + message when lists are empty
4. **Toast notifications:** For create/update/delete actions, show success/failure toast
5. **Responsive:** Works on desktop (primary) and tablet (secondary). Mobile not required but nice-to-have.
6. **Dark theme:** The design system is dark-theme (see DESIGN_SYSTEM.md). The entire app should use a dark background.
