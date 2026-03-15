#!/bin/bash
# =============================================================================
# MentorLearn Analytics — Daily Export (Linux/cron)
# =============================================================================
# Add to crontab:   0 2 * * * /srv/mentorlearn/scripts/run_daily.sh
# =============================================================================

MENTORLEARN_DIR="/srv/mentorlearn/mentorlearn-analytics"
LOG_DIR="/srv/mentorlearn/logs"
LOG_FILE="$LOG_DIR/export_$(date +%Y%m%d).log"

mkdir -p "$LOG_DIR"

echo "============================================================" >> "$LOG_FILE"
echo "MentorLearn Export — $(date)" >> "$LOG_FILE"
echo "============================================================" >> "$LOG_FILE"

cd "$MENTORLEARN_DIR" || exit 1

source .venv/bin/activate

python pipeline/run_all_sites.py --output-dir data >> "$LOG_FILE" 2>&1
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "SUCCESS — all sites exported" >> "$LOG_FILE"
else
    echo "WARNING — one or more sites failed" >> "$LOG_FILE"
    # Optionally: curl -X POST $SLACK_WEBHOOK -d '{"text":"MentorLearn export failed"}'
fi

echo "Done: $(date)" >> "$LOG_FILE"
exit $EXIT_CODE
