@echo off
REM ============================================================
REM  MentorLearn Cloud Dashboard - Daily Regen + Push
REM  Schedule via Windows Task Scheduler at 10:00 AM daily.
REM  Runs independently of Claude Code.
REM ============================================================

set PYTHON=C:\Users\Niv.Medan\Anaconda3\python.exe
set REPO=C:\Users\Niv.Medan\OneDrive - Surgical Science Sweden AB\Documents\Claude\BackOffice Tools\Cloud Dashboard
set LOG=%REPO%\regen_push.log

echo. >> "%LOG%"
echo ===== %DATE% %TIME% ===== >> "%LOG%"

cd /d "%REPO%"

REM 1. Run regen_csv.py
"%PYTHON%" regen_csv.py >> "%LOG%" 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo REGEN FAILED with exit code %ERRORLEVEL% >> "%LOG%"
    exit /b 1
)

REM 2. Stage changed data files
git add "data\site_statistics.csv" "data\simulation_statistics.csv" "data\last_updated.json" "data\adoption_history.json" >> "%LOG%" 2>&1

REM 3. Check if anything staged
git diff --cached --quiet
if %ERRORLEVEL% EQU 0 (
    echo GIT: Nothing to commit - data already up to date. >> "%LOG%"
    goto :done
)

REM 4. Commit with today's date
"%PYTHON%" -c "from datetime import date; print(date.today().strftime('%%Y-%%m-%%d'))" > "%TEMP%\today.txt"
set /p TODAY=<"%TEMP%\today.txt"
git commit -m "data: daily refresh %TODAY%" >> "%LOG%" 2>&1

REM 5. Push to source branch (triggers GitHub Actions -> GitHub Pages)
git push origin source >> "%LOG%" 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo GIT PUSH FAILED >> "%LOG%"
    exit /b 1
)

echo GIT: Pushed successfully. Dashboard will update in ~1 min. >> "%LOG%"

:done
echo DONE at %TIME% >> "%LOG%"
