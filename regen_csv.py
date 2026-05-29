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
