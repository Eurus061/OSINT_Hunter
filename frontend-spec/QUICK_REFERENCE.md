# Quick Reference Card

## API Endpoints (all under `http://localhost:8000`)

| Method | Path | Description |
|---|---|---|
| GET | `/health` | System health status |
| GET | `/api/v1/stats` | Overall statistics |
| GET | `/api/v1/stats/trend?days=7` | N-day trend |
| GET | `/api/v1/stats/sources` | Source distribution |
| GET | `/api/v1/intel?limit=50&search=&severity=&source=` | Intel list |
| GET | `/api/v1/intel/:id` | Intel detail with IOCs |
| POST | `/api/v1/tasks` | Create crawl task `{keywords, time_range, target_type}` |
| GET | `/api/v1/tasks/:id` | Task status |
| GET | `/api/v1/daily-briefing?date=YYYY-MM-DD` | Daily briefing |
| POST | `/api/v1/daily-briefing/send` | Push briefing to Feishu `{date}` |
| GET/POST | `/api/v1/schedules/crawl` | Crawl schedules CRUD |
| PUT/DELETE | `/api/v1/schedules/crawl/:id` | Crawl schedule update/delete |
| POST | `/api/v1/schedules/crawl/:id/run` | Run crawl now |
| GET/POST | `/api/v1/schedules/briefing` | Briefing schedules CRUD |
| PUT/DELETE | `/api/v1/schedules/briefing/:id` | Briefing schedule update/delete |
| POST | `/api/v1/schedules/briefing/:id/send` | Send briefing now |

## Colors (Dark Theme)

```
bg:      #0a0e14    surface:  #131820    surface2: #1a1f2e
border:  #252b3a    text:     #c8ccd4    text2:    #8b919e
cyan:    #39bae6    blue:     #59c2ff    green:    #7fd962
orange:  #ffad66    red:      #f26d78    purple:   #d2a6ff
yellow:  #ffd173
```

## Severity → Color

| critical | high | medium | low | unknown |
|---|---|---|---|---|
| `#f26d78` | `#ffad66` | `#ffd173` | `#7fd962` | `#8b919e` |

## IOC Types → Color

| ip | domain | url | hash_* | email | cve |
|---|---|---|---|---|---|
| `#59c2ff` | `#d2a6ff` | `#7fd962` | `#ffad66` | `#8b919e` | `#f26d78` |

## Pages

| Route | Page | Data Source |
|---|---|---|
| `/` | Dashboard | stats + trend + sources + recent intel |
| `/intel` | Intel List | intel list with search/filter/pagination |
| `/intel/:id` | Intel Detail | single intel + IOCs + 3 tabs |
| `/briefing` | Daily Briefing | briefing by date + push to Feishu |
| `/schedules` | Schedule Mgmt | crawl + briefing CRUD |

## Fonts
- Body: Inter, Segoe UI, Noto Sans SC, system-ui, sans-serif
- Mono (IOC values, code): JetBrains Mono, Cascadia Code, ui-monospace

## Key Numbers
- Nav height: 64px, sticky, backdrop-blur
- Card rounding: 12px, border: 1px solid #252b3a
- Pill badge rounding: 20px
- Content padding: 24px
- Default gap: 16px
