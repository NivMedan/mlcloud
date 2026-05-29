import pandas as pd, os, json, datetime, sys

# Ensure stdout/stderr use UTF-8 on Windows (prevents UnicodeEncodeError from the · character in timestamps)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

DEST_DIR = r"C:\Users\Niv.Medan\OneDrive - Surgical Science Sweden AB\Documents\Claude\BackOffice Tools\Cloud Dashboard\data"
REGIONS = [
    ("Europe", "Europe", "Europe"),
    ("SA",     "SA",     "SA"),
    ("US",     "US",     "US"),
    ("APAC",   "APAC",   "APAC"),
]

# ---------------------------------------------------------------------------
# Freshness check — skip regen if Excels haven't changed since last run,
# or warn if Excels are suspiciously old (crawler may have failed).
# ---------------------------------------------------------------------------
xlsx_paths = [os.path.join(DEST_DIR, f"{r}.xlsx") for _, r, _ in REGIONS]

missing = [p for p in xlsx_paths if not os.path.exists(p)]
if missing:
    for p in missing:
        print(f"ERROR: missing Excel file: {os.path.basename(p)}")
    print("STATUS: error — missing Excel files")
    sys.exit(1)

xlsx_mtimes  = [os.path.getmtime(p) for p in xlsx_paths]
newest_xlsx  = max(xlsx_mtimes)
newest_xlsx_dt = datetime.datetime.fromtimestamp(newest_xlsx)

last_updated_path = os.path.join(DEST_DIR, "last_updated.json")
if os.path.exists(last_updated_path):
    last_regen_dt = datetime.datetime.fromtimestamp(
        os.path.getmtime(last_updated_path)
    )
    if newest_xlsx_dt <= last_regen_dt:
        print(f"SKIP: Excels last modified {newest_xlsx_dt.strftime('%Y-%m-%d %H:%M')} — "
              f"already regenerated at {last_regen_dt.strftime('%Y-%m-%d %H:%M')}. Nothing to do.")
        print("STATUS: skipped — already up to date")
        sys.exit(0)
    else:
        print(f"PROCEED: Excels updated {newest_xlsx_dt.strftime('%Y-%m-%d %H:%M')}, "
              f"last regen was {last_regen_dt.strftime('%Y-%m-%d %H:%M')}.")
else:
    print("PROCEED: No previous last_updated.json — running first regen.")

# Warn if the newest Excel is suspiciously old (crawler may have failed last night)
age_hours = (datetime.datetime.now() - newest_xlsx_dt).total_seconds() / 3600
if age_hours > 26:
    print(f"WARNING: Newest Excel is {age_hours:.1f}h old — crawler may not have run successfully.")

# ---------------------------------------------------------------------------
# Regen: read Excels, concat, write CSVs
# ---------------------------------------------------------------------------
site_dfs = []
sim_dfs  = []
for _menu, out_name, wregion in REGIONS:
    path = os.path.join(DEST_DIR, f"{out_name}.xlsx")
    xl = pd.ExcelFile(path)
    df_site = pd.read_excel(xl, sheet_name="SiteStatistics")
    df_site["WRegion"] = wregion
    site_dfs.append(df_site)
    df_sim = pd.read_excel(xl, sheet_name="SimulationStatistics")
    df_sim["WRegion"] = wregion
    sim_dfs.append(df_sim)
    print(f"{wregion}: {len(df_site)} sites")

sites = pd.concat(site_dfs, ignore_index=True)
sims  = pd.concat(sim_dfs,  ignore_index=True)
sites.to_csv(os.path.join(DEST_DIR, "site_statistics.csv"), index=False)
sims.to_csv(os.path.join(DEST_DIR, "simulation_statistics.csv"), index=False)
print(f"Written: {len(sites)} sites, {len(sims)} sim rows")

# ---------------------------------------------------------------------------
# Write last_updated.json — use Excel mtime so badge reflects data collection
# time, not script run time.
# ---------------------------------------------------------------------------
data_dt = newest_xlsx_dt
day = str(int(data_dt.strftime("%d")))          # strip leading zero
timestamp = data_dt.strftime(f"%b {day}, %Y · %I:%M %p")
meta = {"updated": timestamp, "updated_iso": data_dt.strftime("%Y-%m-%dT%H:%M")}
with open(last_updated_path, "w") as f:
    json.dump(meta, f)
print(f"Timestamp written: {timestamp}")
print(f"STATUS: updated — {len(sites)} sites, {len(sims)} sim rows")

# ---------------------------------------------------------------------------
# Cloud Adoption Tracking — append monthly delta to adoption_history.json
# "adopted" = NumSessionsLastMonth > 0  (matches dashboard "Active Sites" definition)
# ---------------------------------------------------------------------------
ADOPTION_PATH = os.path.join(DEST_DIR, "adoption_history.json")

def _is_online(val):
    if isinstance(val, bool): return val
    if isinstance(val, (int, float)): return bool(val)
    return str(val).strip().lower() in ('true', 'yes', '1', 'online')

# Load or initialise
if os.path.exists(ADOPTION_PATH):
    with open(ADOPTION_PATH, encoding='utf-8') as f:
        adoption = json.load(f)
else:
    adoption = {"records": [], "last_known_state": {}}

last_known    = adoption.get("last_known_state", {})
current_month = datetime.datetime.now().strftime("%Y-%m")
snapshot_date = datetime.datetime.now().strftime("%Y-%m-%d")

# Build current state dict from the freshly generated sites DataFrame
# "adopted" matches the dashboard "Active Sites" definition:
#   SiteType == "Customer Education" AND IsOnline AND NumSessionsOnServerLast12Month > 0
current_state = {}
for _, row in sites.iterrows():
    sid = str(row.get("SiteName", "")).strip()
    if not sid:
        continue
    online     = _is_online(row.get("IsOnline", False))
    slm        = int(row.get("NumSessionsLastMonth", 0) or 0)
    s12m       = int(row.get("NumSessionsOnServerLast12Month", 0) or 0)
    site_type  = str(row.get("SiteType", "")).strip()
    is_cust_ed = site_type == "Customer Education"
    current_state[sid] = {
        "online":      online,
        "sessions_lm": slm,
        "adopted":     is_cust_ed and online and s12m > 0,  # matches dashboard Active Sites
        "customer":    str(row.get("Customer", "")),
        "country":     str(row.get("Country",  "")),
        "region":      str(row.get("WRegion",   "")),
    }

def _make_last_known(state, prev_known, month):
    """Build a new last_known_state, preserving first_seen dates."""
    result = {}
    for sid, info in state.items():
        prev = prev_known.get(sid, {})
        result[sid] = {
            "online":      info["online"],
            "sessions_lm": info["sessions_lm"],
            "adopted":     info["adopted"],
            "first_seen":  prev.get("first_seen", month),
        }
    return result

if not last_known:
    # First run — establish baseline, no delta recorded yet
    adoption["last_known_state"] = _make_last_known(current_state, {}, current_month)
    print(f"Adoption: baseline set ({len(current_state)} sites). Deltas start next run.")
else:
    # New sites: came online AND not seen before
    new_sites = [
        {"siteId": sid, "customer": info["customer"],
         "country": info["country"], "region": info["region"],
         "sessions_lm": info["sessions_lm"]}
        for sid, info in current_state.items()
        if sid not in last_known and info["online"]
    ]

    # Newly adopted: existed before as not-adopted, now has sessions
    newly_adopted = [
        {"siteId": sid, "customer": info["customer"],
         "country": info["country"], "region": info["region"],
         "sessions_lm": info["sessions_lm"],
         "first_seen": last_known[sid].get("first_seen", current_month)}
        for sid, info in current_state.items()
        if sid in last_known
        and not last_known[sid].get("adopted", False)
        and info["adopted"]
    ]

    record = {
        "month":         current_month,
        "snapshot_date": snapshot_date,
        "new_sites":     new_sites,
        "newly_adopted": newly_adopted,
        "totals": {
            "sites":            len(current_state),
            "online":           sum(1 for s in current_state.values() if s["online"]),
            "adopted":          sum(1 for s in current_state.values() if s["adopted"]),
            "new_count":        len(new_sites),
            "activated_count":  len(newly_adopted),
        },
    }

    existing = next((i for i, r in enumerate(adoption["records"])
                     if r.get("month") == current_month), None)
    if existing is not None:
        adoption["records"][existing] = record
        print(f"Adoption: updated {current_month} — {len(new_sites)} new, {len(newly_adopted)} activated")
    else:
        adoption["records"].append(record)
        print(f"Adoption: appended {current_month} — {len(new_sites)} new, {len(newly_adopted)} activated")

    adoption["last_known_state"] = _make_last_known(current_state, last_known, current_month)

with open(ADOPTION_PATH, "w", encoding='utf-8') as f:
    json.dump(adoption, f, indent=2)
print(f"Adoption history saved: {len(adoption['records'])} record(s)")
