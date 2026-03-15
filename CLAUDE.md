# CLAUDE.md — MentorLearn Analytics Portal

This file tells Claude Code how to work with this repository.

---

## Project Summary

MentorLearn Analytics is a global statistics and analytics portal for MentorLearn Cloud (Surgical Science). It provides visibility into simulator usage and training performance across all customer sites worldwide.

**Two products:**
1. **Site dashboard** — self-contained HTML file per institution, data baked in at build time
2. **Global dashboard** — reads `data/global_data.json` at runtime, shows all sites aggregated

---

## Architecture

```
pipeline/sites_config.py     ← single source of truth for site metadata + proficiency threshold
pipeline/mentorlearn_export.py  ← per-site DB → JSON (run once per site per day)
pipeline/run_all_sites.py    ← orchestrator: runs all active sites in parallel
pipeline/inject_site_dashboard.py  ← JSON + template → dist/<site>_dashboard.html
site/site_dashboard_template.html  ← the dashboard UI (no data, placeholder only)
global/global_dashboard.html ← global portal UI
data/                        ← gitignored, runtime JSON outputs
dist/                        ← gitignored, runtime HTML outputs
```

---

## Key Conventions

- **Proficiency threshold** is `PROFICIENCY_THRESHOLD = 75` in `pipeline/sites_config.py`. Never hardcode 75 or 80 anywhere else — always import from `sites_config`.
- **No credentials anywhere in code.** All DB connection strings come from environment variables via `.env`. Pattern: `<PREFIX>_SERVER`, `<PREFIX>_DATABASE`, `<PREFIX>_TRUSTED_CONNECTION`, `<PREFIX>_USER`, `<PREFIX>_PASSWORD`.
- **No data files committed.** `data/` and `dist/` are gitignored. Never add JSON exports or generated HTML to git.
- **No last names.** Privacy rule — first names only, everywhere in the dashboard UI.
- **Admin sessions hidden by default** in all dashboard views.
- **Regions** are exactly: `North America`, `South America`, `EMEA`, `APAC`. Do not add or rename regions without updating both `sites_config.py` and `global_dashboard.html`.

---

## JSON Data Format (v3)

Compressed format. Each site export produces:

```json
{
  "meta": {
    "site_id": "hiae",
    "site_name": "Hospital Israelita Albert Einstein",
    "region": "South America",
    "exported_at": "2026-03-14T02:00:00Z",
    "proficiency_threshold": 75,
    "courses": [...],
    "modules": [...],
    "tasks": [...],
    "groups": [...],
    "simulators": [...]
  },
  "rows": [[...16 fields...], ...]
}
```

**Row field index (16 fields):**
```
[0]  sessionId
[1]  groupIdx       → meta.groups[idx]
[2]  userId
[3]  firstName
[4]  courseIdx      → meta.courses[idx]
[5]  moduleIdx      → meta.modules[idx]
[6]  taskIdx        → meta.tasks[idx]
[7]  startDate      "YYYY-MM-DD HH:MM"
[8]  durationMin    float
[9]  durationStr    "HH:MM:SS"
[10] score          float or null
[11] proficiency    0 or 1  (1 = score >= 75)
[12] trainingType   0=ModuleLibrary, 1=Course
[13] courseType     0=ModLib, 1=Standard, 2=Custom
[14] simulatorIdx   → meta.simulators[idx]
[15] isAdmin        0 or 1
```

---

## Database Schema (SQL Server Express, on-site per institution)

**Schemas:** `[dbo]` (operational), `[curr]` (curriculum)

**Key tables:**
- `[dbo].[Sessions]` — SessionID, User, Start, End, Complete, CurriculaRelationID, CurriculaGroupAssignmentID, PublisherSiteID, SimTypeID, ModuleName
- `[dbo].[tbUsers]` — UserID, LoginName, FirstName (admins have "admin" in LoginName)
- `[dbo].[tbGroups]` / `[dbo].[tbGroups_Users]` — exclude ROOT, Main, Library Assignments
- `[dbo].[SessionsBenchmarkCache]` — SessionID, SessionResult (use MAX per SessionID)
- `[dbo].[Sites]` — SiteID, SiteDesc (physical simulator names)

**Course resolution (priority: Custom > Standard > Module Library):**
- Custom: `Sessions.CurriculaGroupAssignmentID → curr.GroupAssignments → curr.CurriculaTrees.Name`
- Standard: `Sessions.CurriculaRelationID → curr.CurriculaRelations → curr.SimulatorCourseCases → curr.SimulatorCourses → dbo.LocalizedEntities (LocaleID=9)`
- Module Library: `Sessions.ModuleName` directly

---

## Common Tasks

**Add a new site:**
1. Add entry to `pipeline/sites_config.py` with `"active": False`
2. Add env vars to `.env` (see `.env.example`)
3. Test: `python pipeline/run_all_sites.py --site <new_site_id>`
4. Set `"active": True` and commit

**Re-run export for a single site:**
```bash
python pipeline/mentorlearn_export.py --site hiae --output data/hiae.json
```

**Rebuild site dashboard HTML:**
```bash
python pipeline/inject_site_dashboard.py --site hiae
# Output: dist/hiae_dashboard.html
```

**Run full daily pipeline manually:**
```bash
python pipeline/run_all_sites.py
```

**Run for all sites with more parallelism:**
```bash
python pipeline/run_all_sites.py --workers 10
```

---

## What NOT to do

- Do not modify the 16-field row format without updating both `mentorlearn_export.py` and `site_dashboard_template.html` — they must stay in sync.
- Do not commit `.env`, `data/*.json`, or `dist/*.html`.
- Do not invent or mock site data. Only HIAE has real data currently. Other sites are commented out stubs in `sites_config.py`.
- Do not change `PROFICIENCY_THRESHOLD` without re-exporting all site data and noting it in `docs/OPEN_QUESTIONS.md`.

---

## Open Questions

See `docs/OPEN_QUESTIONS.md`. Current blockers:
- OQ-002: SimTypeID mapping (unresolved)
- OQ-003: Completion rate definition (unresolved)
- OQ-005: Deployment target (unresolved)
- OQ-006: GitHub org and access (unresolved)
