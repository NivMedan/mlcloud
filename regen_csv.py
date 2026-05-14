import pandas as pd, os, json, datetime

DEST_DIR = r"C:\Users\Niv.Medan\OneDrive - Surgical Science Sweden AB\Documents\Claude\BackOffice Tools\Cloud Dashboard\data"
REGIONS = [
    ("Europe", "Europe", "Europe"),
    ("SA",     "SA",     "SA"),
    ("US",     "US",     "US"),
    ("APAC",   "APAC",   "APAC"),
]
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
    print(f"{wregion}: {len(df_site)} sites, first cols: {list(df_site.columns[:5])}")

sites = pd.concat(site_dfs, ignore_index=True)
sims  = pd.concat(sim_dfs,  ignore_index=True)
sites.to_csv(os.path.join(DEST_DIR, "site_statistics.csv"), index=False)
sims.to_csv(os.path.join(DEST_DIR, "simulation_statistics.csv"), index=False)
print(f"Written: {len(sites)} sites, {len(sims)} sim rows")
print("Site cols:", list(sites.columns[:8]))

# Write last-updated timestamp for the dashboard badge.
# Use the modification time of the Excel source files, not the script run time,
# so the badge reflects when the data was actually collected.
xlsx_mtimes = [
    os.path.getmtime(os.path.join(DEST_DIR, f"{r}.xlsx"))
    for _, r, _ in REGIONS
]
data_dt = datetime.datetime.fromtimestamp(max(xlsx_mtimes))
day = str(int(data_dt.strftime("%d")))          # strip leading zero
timestamp = data_dt.strftime(f"%b {day}, %Y · %I:%M %p")
meta = {"updated": timestamp, "updated_iso": data_dt.strftime("%Y-%m-%dT%H:%M")}
with open(os.path.join(DEST_DIR, "last_updated.json"), "w") as f:
    json.dump(meta, f)
print(f"Timestamp written: {timestamp}")
