# MentorLearn Cloud Dashboard — Specification

**URL:** https://mldashboard.mentorlearn.com  
**Repository:** https://github.com/SurgicalScience/MLDashboard  
**Last updated:** 2026-05-03

---

## Overview

A React-based analytics dashboard for MentorLearn cloud simulation platform deployments. It gives the MentorLearn team a real-time view of site health, usage, licensing risk, and regional performance across all customer installations worldwide.

---

## Data Source

The dashboard fetches two CSV files served as static assets from the same GitHub Pages origin:

| File | Purpose |
|------|---------|
| `/data/site_statistics.csv` | Main site data (347+ rows, one per site) |
| `/data/simulation_statistics.csv` | Simulation session details by site & simulator |

### Data Pipeline

```
mlsitemngr.mentorlearn.com
        ↓  Playwright (Windows Task Scheduler, 8:30 PM nightly)
Cloud Dashboard\data\  ←  Europe.xlsx, SA.xlsx, US.xlsx, APAC.xlsx
        ↓  regen_csv.py (Claude scheduled task, 10:00 PM)
Cloud Dashboard\data\  ←  site_statistics.csv, simulation_statistics.csv
        ↓  git push → source branch → GitHub Actions → master
mldashboard.mentorlearn.com serves fresh CSVs
```

The Windows Task Scheduler job (`\MentorLearn Reports Daily`) runs `C:\Users\Niv.Medan\Downloads\python\run_ml_cloud_WW.bat`, which executes `ML_cloud_WW.ipynb` via Jupyter nbconvert. The notebook downloads regional Excel reports from mlsitemanager and saves them directly to the `data\` folder.

The Claude scheduled task (`cloud-dashboard-daily-csv-regen`) regenerates the CSVs via `regen_csv.py` and pushes to the `source` branch, triggering GitHub Actions deployment.

---

## Data Schema (Sheet 1)

| Column | Type | Description |
|--------|------|-------------|
| SiteName | string | Unique site identifier |
| IsOnline | 0/1 | Whether the site is currently online |
| Customer | string | Customer organization name |
| Country | string | Country of installation |
| Region | string | Granular US sub-region or broad region (e.g. `NA Mid West`, `APAC`, `South America`) |
| SiteType | string | Installation type classification |
| MLVersion | string | MentorLearn software version |
| DBVersion | string | Database version |
| SiteInstallDate | date | ISO installation date |
| SiteLicenseExpiration | date | License expiry date |
| SiteLicenseExpirationInML | date | License expiry as recorded in ML system |
| StartUsage | date | First recorded usage timestamp |
| LastUsage | date | Most recent activity timestamp |
| MonthsInUse | number | Duration metric |
| UsedLastMonth | 0/1 | Activity flag for last calendar month |
| SimulatorsConnected | number | Number of connected simulators |
| RegisteredUsers | number | Total registered user count |
| ActiveUsers12Months | number | Users active in last 12 months |
| InactiveUsers | number | Inactive user count |
| NumSessionsLastMonth | number | Sessions in last calendar month |
| NumSessionsOnServer | number | Current sessions on server |
| TotalSimulationTimeMinutes | number | Cumulative simulation minutes |
| NumSessionsOnServerLast12Month | number | Sessions in last 12 months |
| SimulationTimeMinutesLast12Month | number | Simulation minutes in last 12 months |
| ActiveUsers | number | Currently active users |
| **WRegion** | string | **Authoritative region bucket used by the dashboard** |

### WRegion — Region Mapping

`WRegion` is the primary field used for all regional filtering and grouping in the dashboard. It normalizes the mixed `Region` column (which contains granular US sub-regions like `NA Mid West`, `NA Southeast` alongside country-based entries like `APAC`) into clean top-level buckets:

| WRegion value | Covers |
|---------------|--------|
| `US` | All North American sub-regions (NA Mid West, NA Southeast, NA Central, NA West, NA North East, NA Mid Atlantic, NA HS, NA Central) |
| `Europe` | All European country installations |
| `APAC` | Asia-Pacific installations |
| `SA` | South America installations |

> **Why WRegion exists:** The `Region` column mixes US sub-region labels with country/continent names, making consistent grouping impossible. `WRegion` was added as a corrected, standardized override.

---

## Dashboard Sections & KPIs

### Summary Cards
- Total Sites
- Active Sites (IsOnline = 1)
- Total Sessions (last month & last 12 months)
- Total Customers
- Unique Simulators

### Usage Analytics
- Sessions by region & country (hierarchical drill-down using WRegion → Country)
- Sessions by simulator type
- Sessions by module (last 12 months)
- Active users by period and 12-month history
- Total simulation time (minutes)

### Site Health & Renewal Risk
- Sites with no activity in last 12 months
- Sites with no activity in last 6 months + license expiring within 2 months
- Sites at risk of non-renewal (combined metric)
- Online / offline status

### Customer Analysis
- Sites by customer type (3D pie chart)
- Top customers by session count
- Customer segmentation with type filtering

### Infrastructure
- Simulators connected per site
- Registered vs active users
- Online/offline site status

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| UI framework | React |
| Charts | Recharts (bar, line, area, composed) |
| 3D visualization | Three.js (3D pie charts) |
| Data viz (supplementary) | D3.js |
| Styling | Tailwind CSS |
| Authentication | Azure AD / Microsoft Entra (MSAL browser) — Tenant: `3c0f1beb-2a4a-4418-9270-8e9219bdc20e` |
| Export | html2canvas → PDF |
| Build tool | Vite |
| Hosting | GitHub Pages → `mldashboard.mentorlearn.com` (CNAME) |

---

## Authentication

The dashboard uses **Microsoft Entra ID (Azure AD)** via `@azure/msal-browser`. Users log in with their Surgical Science Microsoft account. The Tenant ID is `3c0f1beb-2a4a-4418-9270-8e9219bdc20e`.

---

## Deployment

The app is a static build deployed to GitHub Pages. Changes to `main` branch trigger a new build. The custom domain `mldashboard.mentorlearn.com` is mapped via the `CNAME` file in the repo root.

---

## Known Issues

See [HANDOFF.md](./HANDOFF.md) for current open issues and data bugs.
