# Open Questions & Pending Decisions

Decisions that must be made before the affected features can be considered complete. Each item has a status, owner field, and clear impact statement.

---

## ✅ RESOLVED

### OQ-001 — Proficiency Threshold
**Decision:** Score ≥ 75% → `proficiency = 1`
**Decided by:** Niv Medan (business decision, 2026-03-14)
**Impact:**
- The v3 JSON export was built against an assumed threshold of 80% — a **re-export is required**
- `mentorlearn_export.py` must be updated: change the proficiency condition from `>= 80` to `>= 75`
- The Proficiency Rate KPI on the site dashboard will shift after re-export

---

## 🔴 OPEN

### OQ-002 — SimTypeID → Simulator Type Mapping
**Status:** Unresolved
**Owner:** TBD
**Question:** What are the simulator type names stored in the DB?
**Action required:**
```sql
SELECT * FROM [curr].[SimulatorTypes]
```
Run against HIAE DB and map `SimTypeID` integer values to human-readable simulator type names. Update `mentorlearn_export.py` to include this mapping.

**Impact:** Simulator comparison table in the site dashboard currently shows raw IDs or unmapped values. Affects any simulator-type filtering in the global dashboard.

---

### OQ-003 — Completion Rate Definition
**Status:** Unresolved
**Owner:** TBD — requires input from Product and Customer Success
**Question:** Which definition of "completion rate" should be added as a KPI?

| Option | Definition | Data source | Complexity |
|--------|-----------|-------------|------------|
| A — Proficiency Rate | % of completed sessions with score ≥ 75 | Already built | ✅ Done |
| B — Session Completion Rate | % of started sessions that reached `Complete=1` | `Sessions` table | Low |
| C — Curriculum Completion Rate | % of assigned curriculum tasks completed per trainee | `CurriculaTree` task count vs completed tasks | High — most educationally meaningful |

**Recommendation:** Option C is the most meaningful for Customer Success and churn detection, but requires additional DB queries. Options A and B can coexist on the dashboard without conflict.

**Impact:** Affects KPI card count, export report content, and at-risk customer detection logic in the global dashboard.

---

### OQ-004 — Additional Site DB Connections
**Status:** In progress — HIAE is the only connected site
**Owner:** Niv Medan + regional CS/Service leads
**Question:** Which sites should be onboarded next, and who provides the DB connection credentials?

**Process:**
1. Site IT provides: server address, DB name, auth method
2. Add entry to `SITES` in `global/sites_config.py` (no credentials in repo — use `.env`)
3. Test aggregator connection
4. Verify data quality (session count, date range, course resolution)
5. Mark site `"active": True`

**Regions awaiting sites:** North America, EMEA, APAC (all currently empty)

**Impact:** Global dashboard world map and regional comparison charts will remain sparse until multiple sites are connected. Do not use placeholder or mock data.

---

### OQ-005 — Deployment Target
**Status:** Unresolved
**Owner:** TBD — requires IT / infrastructure decision
**Question:** Where will the global dashboard be hosted?

| Option | Pros | Cons |
|--------|------|------|
| Netlify (public) | Fast, zero infra overhead | Data sensitivity concerns |
| Internal server | Full control, behind VPN | Requires IT provisioning |
| SharePoint / intranet | Already accessible to Sales, CS, GLT | Limited for real-time data |

**Impact:** Determines CI/CD setup, access control model, and how `global_data.json` is refreshed (cron job, GitHub Action, or scheduled task on internal machine).

---

### OQ-006 — Repo Access & Maintainership
**Status:** Unresolved
**Owner:** Niv Medan
**Question:** Under which GitHub organisation should this repo live, and who has write access?

Suggested structure:
- **Org:** Surgical Science (or a dedicated MentorLearn org)
- **Visibility:** Private
- **Write access:** Niv Medan + designated developer(s)
- **Read access:** Product, Sales, CS leads (for documentation and issue tracking)

---

## Backlog (known future work, not blocking current release)

- [ ] Schedule `global_aggregator.py` to run daily automatically
- [ ] Add license expiration tracking to global dashboard (requires license table schema)
- [ ] Build account review report export (PDF or HTML) for CS team
- [ ] Add success story highlighting logic (define "success" threshold — % above regional average?)
- [ ] Evaluate whether `global_data.json` should be replaced by a live API as site count grows
