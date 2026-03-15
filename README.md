# MentorLearn Analytics Portal

A global statistics and analytics portal for **MentorLearn Cloud** — providing real-time visibility into customer activity, usage trends, and deployment status across the full Surgical Science simulator install base.

**Audiences:** Customer admins (institution-level view) · Product · Sales · Customer Success · Service · GLT

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    PRODUCTION SERVER (central)                  │
│                                                                 │
│  ┌─────────────┐   runs daily    ┌─────────────────────────┐   │
│  │  Task Sched │ ──────────────► │  run_all_sites.py       │   │
│  │  / cron     │                 │  (orchestrator)         │   │
│  └─────────────┘                 └────────────┬────────────┘   │
│                                               │ N workers       │
│                           ┌───────────────────┼──────────────┐  │
│                           ▼                   ▼              ▼  │
│                    export hiae         export site2   export … │
│                           └───────────────────┴──────────────┘  │
│                                               │                  │
│                                         data/                    │
│                                          ├── hiae.json           │
│                                          ├── global_data.json    │
│                                          └── last_run.json       │
└──────────────────────────────────────────┬──────────────────────┘
                                           │ static file serving
                              ┌────────────▼──────────────┐
                              │   Web Server / Netlify     │
                              └────────────┬──────────────┘
                                           │
                    ┌──────────────────────┴──────────────────┐
                    ▼                                          ▼
         Site dashboard                             Global dashboard
         hiae_dashboard.html                        global_dashboard.html
         (self-contained HTML,                      (reads global_data.json
          data baked in at build time)               at runtime via fetch)
```

### Key design decisions
- **No database on the internet.** All DB queries run on the production server behind the firewall.
- **No backend API needed.** Site dashboard = self-contained HTML. Global dashboard = HTML + one JSON fetch.
- **300-site ready.** Thread pool orchestrator. Each site runs independently; failures don't block others.
- **No data in Git.** JSON exports and generated HTML are `.gitignore`d. Repo = code + config only.

---

## Repository Structure

```
mentorlearn-analytics/
│
├── site/
│   └── site_dashboard_template.html     # Template only — no data, placeholder comment
│
├── global/
│   └── global_dashboard.html            # Reads global_data.json at runtime
│
├── pipeline/
│   ├── sites_config.py                  # Site registry — metadata only, no credentials
│   ├── mentorlearn_export.py            # Per-site DB → JSON export
│   ├── run_all_sites.py                 # Daily orchestrator
│   ├── inject_site_dashboard.py         # JSON + template → dist/hiae_dashboard.html
│   └── .env.example                     # Credential template
│
├── scripts/
│   ├── run_daily.bat                    # Windows Task Scheduler wrapper
│   └── run_daily.sh                     # Linux cron wrapper
│
├── .github/workflows/
│   └── daily_export.yml                 # CI: config validation + linting
│
├── data/         ← gitignored. JSON exports written here at runtime.
├── dist/         ← gitignored. Generated site dashboards written here.
├── logs/         ← gitignored. Daily run logs.
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Prerequisites (Production Server)

| Requirement | Notes |
|-------------|-------|
| Windows Server 2019+ or Linux | Windows needed for Trusted Connection to SQL Server |
| Python 3.11+ | python.org |
| ODBC Driver 17 for SQL Server | Microsoft download |
| Network access to all site SQL Server instances | Port 1433 (or named pipe for local) |
| Web server (IIS / nginx) or Netlify | To serve `data/` and `dist/` as static files |

---

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/<your-org>/mentorlearn-analytics.git
cd mentorlearn-analytics
```

### 2. Install dependencies
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux:   source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure credentials
```bash
cp pipeline/.env.example .env
# Edit .env — fill in DB connection values for each active site
```

### 4. Test connectivity
```bash
python pipeline/run_all_sites.py --site hiae
# Should print: ✅ Hospital Israelita Albert Einstein — Xs
# Check that data/hiae.json was created
```

### 5. Schedule the daily job

**Windows Task Scheduler:**
1. Create Basic Task → Daily at 02:00
2. Action: `C:\MentorLearn\mentorlearn-analytics\scripts\run_daily.bat`
3. Run whether user is logged on or not ✅
4. Run with highest privileges ✅

**Linux cron:**
```
0 2 * * * /srv/mentorlearn/mentorlearn-analytics/scripts/run_daily.sh
```

### 6. Web server config

Serve the project folder statically. The server must expose:
- `data/global_data.json` — consumed by the global dashboard at runtime
- `dist/<site_id>_dashboard.html` — one per site

**IIS:** Add `application/json` MIME type for `.json` if not already present.  
**Netlify:** Add `data/` and `dist/` to the publish directory; trigger a deploy after each daily run.

---

## Daily Pipeline — What Happens

```
02:00  run_daily.bat / run_daily.sh
  └── run_all_sites.py
        ├── [thread 1] mentorlearn_export.py --site hiae
        │     queries HIAE SQL Server → writes data/hiae.json
        ├── [thread 2] mentorlearn_export.py --site site2   (when added)
        │     ...
        ├── (all threads complete)
        ├── builds data/global_data.json  (aggregated stats, no raw rows)
        └── writes data/last_run.json     (success/fail manifest)

  (optional post-step per site)
  └── inject_site_dashboard.py --site hiae
        data/hiae.json + site/site_dashboard_template.html
        → dist/hiae_dashboard.html  (self-contained, shareable)
```

---

## Adding a New Site

1. **Get DB credentials** from site IT (server, DB name, auth method)

2. **Add to `pipeline/sites_config.py`:**
```python
{
    "id":         "new_site_id",
    "name":       "Full Institution Name",
    "short_name": "ABBREV",
    "env_prefix": "NEWSITE",
    "city":       "City",
    "country":    "Country",
    "region":     "EMEA",    # North America | South America | EMEA | APAC
    "lat":        51.5074,
    "lon":        -0.1278,
    "active":     False,     # set True after testing
},
```

3. **Add to `.env`:**
```
NEWSITE_SERVER=192.168.1.100\SQLEXPRESS
NEWSITE_DATABASE=MentorLearnDB
NEWSITE_TRUSTED_CONNECTION=no
NEWSITE_USER=mentorlearn_reader
NEWSITE_PASSWORD=<password>
```

4. **Test:**
```bash
python pipeline/run_all_sites.py --site new_site_id
```

5. **Set `"active": True`** and commit. Next daily run includes the new site automatically.

---

## Data Files (never in Git)

| File | Created by | Contents |
|------|-----------|----------|
| `data/<site_id>.json` | `mentorlearn_export.py` | All sessions, compressed (~14 MB/site) |
| `data/global_data.json` | `run_all_sites.py` | Aggregated stats only — no raw rows |
| `data/last_run.json` | `run_all_sites.py` | Run manifest: timestamp, success/fail per site |
| `dist/<site_id>_dashboard.html` | `inject_site_dashboard.py` | Self-contained dashboard, data embedded |

---

## Proficiency Threshold

**Score ≥ 75% = proficient.** Confirmed business decision 2026-03-14.  
Defined once in `pipeline/sites_config.py` as `PROFICIENCY_THRESHOLD = 75`. All scripts read from this constant.

---

## Regions

| Region | Covers |
|--------|--------|
| North America | US, Canada |
| South America | Latin America — HIAE pilot is here |
| EMEA | Europe, Middle East, Africa |
| APAC | Asia-Pacific |

---

## Security & Privacy

- No credentials in the repository (`.env` is gitignored)
- No data files in the repository (`data/`, `dist/`, `logs/` are gitignored)
- First names only — no last names anywhere in the dashboard
- Admin sessions hidden by default
- No patient data — training metadata and scores only

---

## Troubleshooting

| Symptom | Check |
|---------|-------|
| `Missing env var: HIAE_SERVER` | `.env` missing or not in working directory |
| `Connection failed` | ODBC Driver 17 installed? Server reachable on 1433? |
| `global_data.json` not updating | Check `data/last_run.json` for failed sites |
| Dashboard shows stale data | Verify daily job ran — check `logs/export_YYYYMMDD.log` |
| `DB_DATA_PLACEHOLDER not found` | Wrong template file passed to injector |

---

## Open Questions

See [`docs/OPEN_QUESTIONS.md`](docs/OPEN_QUESTIONS.md) for pending decisions before full production go-live.
