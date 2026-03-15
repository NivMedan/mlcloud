# =============================================================================
# MentorLearn Analytics — Per-Site DB Export Script
# =============================================================================
# Exports session data from a single site's MentorLearnDB (SQL Server Express)
# to a compressed JSON file consumed by the site dashboard template.
#
# Usage (manual):
#   python mentorlearn_export.py --site hiae --output ./data/hiae.json
#
# Usage (automated — called by run_all_sites.py):
#   python mentorlearn_export.py --site hiae --output /srv/mentorlearn/data/hiae.json
#
# Requirements:
#   pip install pyodbc pandas python-dotenv
#   ODBC Driver 17 for SQL Server must be installed on the machine running this script
#
# Environment variables (see .env.example):
#   <PREFIX>_SERVER              e.g. HIAE_SERVER=.\SQLEXPRESS
#   <PREFIX>_DATABASE            e.g. HIAE_DATABASE=MentorLearnDB
#   <PREFIX>_TRUSTED_CONNECTION  yes | no
#   <PREFIX>_USER                (if not using trusted connection)
#   <PREFIX>_PASSWORD            (if not using trusted connection)
# =============================================================================

import argparse
import json
import os
import sys
from datetime import datetime

import pandas as pd
import pyodbc
from dotenv import load_dotenv

load_dotenv()

# Import shared config
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from pipeline.sites_config import SITES, PROFICIENCY_THRESHOLD

# =============================================================================
# CLI
# =============================================================================

parser = argparse.ArgumentParser(description='Export MentorLearn site data to JSON')
parser.add_argument('--site',   required=True, help='Site ID from sites_config.py (e.g. hiae)')
parser.add_argument('--output', required=True, help='Output path for the JSON file')
parser.add_argument('--from',   dest='date_from', default='2020-01-01', help='Start date YYYY-MM-DD')
parser.add_argument('--to',     dest='date_to',   default=datetime.now().strftime('%Y-%m-%d'), help='End date YYYY-MM-DD')
args = parser.parse_args()

# =============================================================================
# RESOLVE SITE CONFIG
# =============================================================================

site = next((s for s in SITES if s['id'] == args.site), None)
if not site:
    print(f"❌ Unknown site '{args.site}'. Check pipeline/sites_config.py.")
    sys.exit(1)

if not site['active']:
    print(f"⚠️  Site '{args.site}' is marked inactive. Skipping.")
    sys.exit(0)

prefix = site['env_prefix']

server    = os.getenv(f'{prefix}_SERVER')
database  = os.getenv(f'{prefix}_DATABASE', 'MentorLearnDB')
trusted   = os.getenv(f'{prefix}_TRUSTED_CONNECTION', 'yes').lower() == 'yes'
db_user   = os.getenv(f'{prefix}_USER', '')
db_pass   = os.getenv(f'{prefix}_PASSWORD', '')

if not server:
    print(f"❌ Missing env var: {prefix}_SERVER. Check your .env file.")
    sys.exit(1)

# =============================================================================
# CONNECTION
# =============================================================================

print(f"[{site['name']}] Connecting to {server} / {database}...")

if trusted:
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"Trusted_Connection=yes;"
    )
else:
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={db_user};"
        f"PWD={db_pass};"
    )

try:
    conn = pyodbc.connect(conn_str, timeout=30)
    print(f"[{site['name']}] ✅ Connected")
except Exception as e:
    print(f"[{site['name']}] ❌ Connection failed: {e}")
    sys.exit(1)

# =============================================================================
# MAIN QUERY
# Three course resolution paths, priority: Custom > Standard > Module Library
# =============================================================================

print(f"[{site['name']}] Querying sessions {args.date_from} → {args.date_to}...")

query = f"""
SELECT
    s.SessionID,
    u.UserID,
    u.LoginName,
    u.FirstName,
    DATEDIFF(SECOND, s.Start, s.[End]) / 60.0 AS DurationMin,
    s.Start AS StartTime,
    sbc.SessionResult AS Score,
    CASE WHEN sbc.SessionResult >= {PROFICIENCY_THRESHOLD} THEN 'YES' ELSE 'NO' END AS Proficiency,
    ISNULL(si.SiteDesc, 'Unknown') AS Simulator,

    -- Course name: Custom > Standard > Module Library
    CASE
        WHEN s.CurriculaGroupAssignmentID > 0
             AND ct.Name NOT LIKE 'NAME_%'
             AND ct.Name IS NOT NULL THEN ct.Name
        WHEN le_course.StringData IS NOT NULL  THEN le_course.StringData
        ELSE 'Module Library'
    END AS CourseName,

    -- Course type: 0=Module Library, 1=Standard, 2=Custom
    CASE
        WHEN s.CurriculaGroupAssignmentID > 0
             AND ct.Name NOT LIKE 'NAME_%'
             AND ct.Name IS NOT NULL THEN 'Custom'
        WHEN le_course.StringData IS NOT NULL  THEN 'Standard'
        ELSE 'Module Library'
    END AS CourseType,

    -- Training type: Course or Module Library
    CASE
        WHEN s.CurriculaGroupAssignmentID > 0
             AND ct.Name NOT LIKE 'NAME_%'
             AND ct.Name IS NOT NULL THEN 'Course'
        WHEN le_course.StringData IS NOT NULL  THEN 'Course'
        ELSE 'Module Library'
    END AS TrainingType,

    -- Module name (localized if available, else raw)
    ISNULL(le_module.StringData, s.ModuleName) AS ModuleName,

    -- Task name (raw simulator task)
    s.ModuleName AS TaskName

FROM [dbo].[Sessions] s

LEFT JOIN [dbo].[tbUsers] u
    ON u.UserID = s.[User]

LEFT JOIN (
    SELECT SessionID, MAX(SessionResult) AS SessionResult
    FROM [dbo].[SessionsBenchmarkCache]
    GROUP BY SessionID
) sbc ON sbc.SessionID = s.SessionID

LEFT JOIN [dbo].[Sites] si
    ON si.SiteID = s.PublisherSiteID

LEFT JOIN [curr].[CurriculaRelations] cr
    ON cr.RelationID = s.CurriculaRelationID
LEFT JOIN (
    SELECT CurriculaBaseID,
           MIN(InternalCourseID) AS InternalCourseID,
           MIN(InternalModuleID) AS InternalModuleID
    FROM [curr].[SimulatorCourseCases]
    GROUP BY CurriculaBaseID
) scc ON scc.CurriculaBaseID = cr.CurriculaBaseID
LEFT JOIN [curr].[SimulatorCourses] sc
    ON sc.InternalCourseID = scc.InternalCourseID
LEFT JOIN [dbo].[LocalizedEntities] le_course
    ON le_course.EntityTokenID = sc.EntityTokenID
    AND le_course.LocaleID = 9
LEFT JOIN [curr].[SimulatorModules] smmod
    ON smmod.SimulationModuleID = scc.InternalModuleID
LEFT JOIN [dbo].[LocalizedEntities] le_module
    ON le_module.EntityTokenID = smmod.EntityTokenID
    AND le_module.LocaleID = 9

LEFT JOIN [curr].[GroupAssignments] ga
    ON ga.CurriculaGroupAssignmentID = s.CurriculaGroupAssignmentID
    AND s.CurriculaGroupAssignmentID > 0
LEFT JOIN [curr].[CurriculaTrees] ct
    ON ct.CurriculaTreeID = ga.CurriculaTreeID

WHERE s.Start >= '{args.date_from}'
  AND s.Start <= '{args.date_to}'
  AND s.[End] IS NOT NULL
  AND s.Complete = 1

ORDER BY s.Start DESC
"""

df = pd.read_sql(query, conn)
print(f"[{site['name']}]   → {len(df):,} sessions loaded")

# =============================================================================
# GROUP RESOLUTION
# =============================================================================

print(f"[{site['name']}] Resolving user groups...")
user_groups = pd.read_sql("""
    SELECT gu.UserID, MIN(g.GroupName) AS GroupName
    FROM [dbo].[tbGroups_Users] gu
    JOIN [dbo].[tbGroups] g ON g.GroupID = gu.GroupID
    WHERE g.GroupName NOT IN ('ROOT', 'Main', 'Library Assignments')
    GROUP BY gu.UserID
""", conn)

if 'Group' in df.columns:
    df = df.drop(columns=['Group'])
df = df.merge(user_groups, on='UserID', how='left')
df.rename(columns={'GroupName': 'Group'}, inplace=True)
print(f"[{site['name']}]   → Group coverage: {df['Group'].notna().sum():,} / {len(df):,}")

conn.close()

# =============================================================================
# POST-PROCESSING
# =============================================================================

df['DurationStr'] = df['DurationMin'].apply(
    lambda m: f"{int(m//60):02d}:{int(m%60):02d}:{int((m*60)%60):02d}"
    if pd.notna(m) else '00:00:00'
)

df['isAdmin'] = df['LoginName'].str.lower().str.contains('admin', na=False)
print(f"[{site['name']}]   → Admin sessions: {df['isAdmin'].sum():,}")

# =============================================================================
# COMPRESS: string lookup indices
#
# Field indices in output rows (16 fields):
#   [0]  sessionId      int
#   [1]  groupIdx       int → meta.groups[idx]
#   [2]  userId         int
#   [3]  firstName      string
#   [4]  courseIdx      int → meta.courses[idx]
#   [5]  moduleIdx      int → meta.modules[idx]
#   [6]  taskIdx        int → meta.tasks[idx]
#   [7]  startDate      string 'YYYY-MM-DD HH:MM'
#   [8]  durationMin    float
#   [9]  durationStr    string 'HH:MM:SS'
#   [10] score          float or null
#   [11] proficiency    0=No, 1=Yes  (threshold: >= PROFICIENCY_THRESHOLD)
#   [12] trainingType   0=Module Library, 1=Course
#   [13] courseType     0=Module Library, 1=Standard, 2=Custom
#   [14] simulatorIdx   int → meta.simulators[idx]
#   [15] isAdmin        0 or 1
# =============================================================================

print(f"[{site['name']}] Compressing...")

courses    = {v: i for i, v in enumerate(df['CourseName'].unique())}
modules    = {v: i for i, v in enumerate(df['ModuleName'].unique())}
tasks      = {v: i for i, v in enumerate(df['TaskName'].unique())}
groups     = {v: i for i, v in enumerate(df['Group'].fillna('Unassigned').unique())}
simulators = {v: i for i, v in enumerate(df['Simulator'].unique())}

meta = {
    'site_id':    site['id'],
    'site_name':  site['name'],
    'region':     site['region'],
    'country':    site['country'],
    'city':       site['city'],
    'lat':        site['lat'],
    'lon':        site['lon'],
    'exported_at': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
    'proficiency_threshold': PROFICIENCY_THRESHOLD,
    'courses':    list(courses.keys()),
    'modules':    list(modules.keys()),
    'tasks':      list(tasks.keys()),
    'groups':     list(groups.keys()),
    'simulators': list(simulators.keys()),
}

records = []
for _, row in df.iterrows():
    records.append([
        int(row['SessionID']),
        groups.get(row['Group'] if pd.notna(row['Group']) else 'Unassigned', 0),
        int(row['UserID']) if pd.notna(row['UserID']) else 0,
        str(row['FirstName']) if pd.notna(row['FirstName']) else '',
        courses.get(row['CourseName'], 0),
        modules.get(row['ModuleName'], 0),
        tasks.get(row['TaskName'], 0),
        str(row['StartTime'])[:16] if pd.notna(row['StartTime']) else '',
        round(float(row['DurationMin']), 1) if pd.notna(row['DurationMin']) else 0,
        str(row['DurationStr']),
        round(float(row['Score']), 1) if pd.notna(row['Score']) else None,
        1 if row['Proficiency'] == 'YES' else 0,
        0 if row['TrainingType'] == 'Module Library' else 1,
        0 if row['CourseType'] == 'Module Library' else (1 if row['CourseType'] == 'Standard' else 2),
        simulators.get(row['Simulator'], 0),
        1 if row['isAdmin'] else 0,
    ])

output = {'meta': meta, 'rows': records}

os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
with open(args.output, 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=True, separators=(',', ':'))

size_mb = os.path.getsize(args.output) / 1024 / 1024
print(f"[{site['name']}] ✅ {len(records):,} sessions → {size_mb:.1f} MB → {args.output}")
