@echo off
REM =============================================================================
REM MentorLearn Analytics — Daily Export (Windows Task Scheduler)
REM =============================================================================
REM Schedule this script to run daily at 02:00 on the central aggregation server.
REM
REM Setup:
REM   1. Place this file at C:\MentorLearn\run_daily.bat
REM   2. Open Task Scheduler → Create Basic Task
REM   3. Trigger: Daily at 02:00
REM   4. Action: Start a program → C:\MentorLearn\run_daily.bat
REM   5. Run whether user is logged on or not
REM   6. Run with highest privileges: checked
REM =============================================================================

SET MENTORLEARN_DIR=C:\MentorLearn\mentorlearn-analytics
SET PYTHON=C:\Python311\python.exe
SET LOG_DIR=C:\MentorLearn\logs
SET LOG_FILE=%LOG_DIR%\export_%DATE:~10,4%%DATE:~4,2%%DATE:~7,2%.log

IF NOT EXIST %LOG_DIR% MKDIR %LOG_DIR%

echo ============================================================ >> %LOG_FILE%
echo MentorLearn Export — %DATE% %TIME% >> %LOG_FILE%
echo ============================================================ >> %LOG_FILE%

cd /d %MENTORLEARN_DIR%

%PYTHON% pipeline\run_all_sites.py --output-dir data >> %LOG_FILE% 2>&1

IF %ERRORLEVEL% EQU 0 (
    echo. >> %LOG_FILE%
    echo SUCCESS — all sites exported >> %LOG_FILE%
) ELSE (
    echo. >> %LOG_FILE%
    echo WARNING — one or more sites failed. Check log above. >> %LOG_FILE%
    REM Optionally send an alert email here using PowerShell or blat.exe
)

echo Done: %TIME% >> %LOG_FILE%
