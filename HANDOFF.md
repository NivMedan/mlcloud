# MentorLearn Cloud Dashboard — Handoff & Issue Log

**Date:** 2026-05-03

---

## 🔴 Active Bug: Europe Region Not Visible

### Symptom
The Europe region filter on the dashboard shows no sites / no data.

### Root Cause — Data Corruption in Spreadsheet

The `WRegion` column in Sheet 1 of the Google Sheets data source has been accidentally bulk-overwritten. **All 171 rows currently have `WRegion = "Europe"`**, regardless of the site's actual geography.

This means:
- All non-European sites (US, APAC, SA) lost their correct `WRegion` value
- The dashboard cannot correctly separate Europe from other regions
- All region filters (US, APAC, SA) will return incorrect or empty results
- The Europe filter, rather than showing actual European sites, would return all 171 sites

The `Country` column confirms the corruption: **zero rows contain a European country name** (no France, Germany, UK, Sweden, etc.), which means either the European site records are missing entirely from the dataset, or their country fields were also overwritten.

**This is a spreadsheet data problem, not a code bug.**

### How to Fix

1. Open the Google Sheet:  
   https://docs.google.com/spreadsheets/d/182cA0vOxBOirWIeMR19zEEDMWMaufbrQGdhxEOJ0tkI/edit

2. In the `WRegion` column (column Z, the last column), restore the correct value for each row:
   - Sites in the US and Canada → `US`
   - Sites in European countries → `Europe`
   - Sites in Asia-Pacific → `APAC`
   - Sites in South America → `SA`

3. Verify that European site rows exist with correct `Country` values (e.g. Sweden, Germany, France, UK). If those rows are missing, they need to be re-added.

4. After saving the sheet, refresh the dashboard — it re-fetches CSV on load, so no code deployment is needed.

### Reference: Correct WRegion Values by Region Logic

| Site geography | Correct WRegion |
|----------------|-----------------|
| United States, Canada | `US` |
| Europe (any country) | `Europe` |
| Japan, Australia, Singapore, India, Korea, etc. | `APAC` |
| Brazil, Colombia, Mexico, Panama, Ecuador, etc. | `SA` |

> Note: Mexico and some Latin American countries currently appear under `Region = "South America"` in the raw data — confirm whether these should be `SA` or a separate bucket.

---

## Architecture Notes for Handoff

### Region Field Design
The `Region` column in the spreadsheet is **not used directly** for dashboard region grouping. It contains a mix of granular US sub-regions (`NA Mid West`, `NA Southeast`, `NA HS`, etc.) and broad labels (`APAC`, `South America`). This inconsistency makes it unsuitable for top-level region filtering.

`WRegion` was introduced as a corrected, flat override field. The dashboard reads `WRegion` as the authoritative region for all grouping and filtering. Any future regional changes should be made in `WRegion`, not `Region`.

### Data Flow
```
Google Sheets (CSV export)
        ↓  fetch on page load
   Dashboard parses CSV
        ↓
   WRegion used for region filter
   Country used for country drill-down
   Region used for US sub-region breakdown
```

### No Backend
The dashboard is fully static — no server, no database. All data comes from the Google Sheets CSV export URL. Refreshing the page re-fetches the latest data.

### Deployment
- Repository: https://github.com/SurgicalScience/MLDashboard
- Hosting: GitHub Pages
- Domain: mldashboard.mentorlearn.com (CNAME in repo root)
- To deploy: push to `main` branch

---

## Contacts

| Role | Details |
|------|---------|
| Data owner (spreadsheet) | Verify who last edited the WRegion column — check Google Sheets version history (File → Version history → See version history) |
| Dashboard code | See GitHub repo contributors |
