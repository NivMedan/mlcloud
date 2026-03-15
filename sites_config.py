# =============================================================================
# MentorLearn Analytics — Sites Registry
# =============================================================================
# This file contains METADATA only. No credentials, no passwords.
# All connection strings are resolved at runtime from environment variables.
#
# To add a new site:
#   1. Add an entry to SITES below
#   2. Add matching env vars to .env (copy pattern from .env.example)
#   3. Set "active": True when the site is ready
#
# env_prefix convention:
#   HIAE  → HIAE_SERVER, HIAE_DATABASE, HIAE_TRUSTED_CONNECTION, HIAE_USER, HIAE_PASSWORD
# =============================================================================

SITES = [

    # ── SOUTH AMERICA ──────────────────────────────────────────────────────
    {
        "id":          "hiae",
        "name":        "Hospital Israelita Albert Einstein",
        "short_name":  "HIAE",
        "env_prefix":  "HIAE",
        "city":        "São Paulo",
        "country":     "Brazil",
        "region":      "South America",
        "lat":         -23.5505,
        "lon":         -46.6333,
        "active":      True,
    },

    # ── NORTH AMERICA ──────────────────────────────────────────────────────
    # {
    #     "id":         "site_na_001",
    #     "name":       "",
    #     "short_name": "",
    #     "env_prefix": "NA001",
    #     "city":       "",
    #     "country":    "",
    #     "region":     "North America",
    #     "lat":        0.0,
    #     "lon":        0.0,
    #     "active":     False,
    # },

    # ── EMEA ───────────────────────────────────────────────────────────────
    # {
    #     "id":         "site_emea_001",
    #     "name":       "",
    #     "short_name": "",
    #     "env_prefix": "EMEA001",
    #     "city":       "",
    #     "country":    "",
    #     "region":     "EMEA",
    #     "lat":        0.0,
    #     "lon":        0.0,
    #     "active":     False,
    # },

    # ── APAC ───────────────────────────────────────────────────────────────
    # {
    #     "id":         "site_apac_001",
    #     "name":       "",
    #     "short_name": "",
    #     "env_prefix": "APAC001",
    #     "city":       "",
    #     "country":    "",
    #     "region":     "APAC",
    #     "lat":        0.0,
    #     "lon":        0.0,
    #     "active":     False,
    # },

]

# Valid region values — do not change without updating the global dashboard
REGIONS = ["North America", "South America", "EMEA", "APAC"]

# Proficiency threshold (confirmed business decision, 2026-03-14)
PROFICIENCY_THRESHOLD = 75
