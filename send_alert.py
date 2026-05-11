"""
Cloud Dashboard update alert mailer.
Reads credentials from email_config.json (never committed to git).

email_config.json format:
{
  "smtp_host":     "smtp.gmail.com",
  "smtp_port":     587,
  "sender":        "nivmedan@gmail.com",
  "app_password":  "<Gmail App Password>",
  "recipient":     "nivmedan@gmail.com"
}
"""

import json, smtplib, sys, os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "email_config.json")

def load_config():
    if not os.path.exists(CONFIG_FILE):
        print(f"ERROR: {CONFIG_FILE} not found. Create it with SMTP credentials.")
        sys.exit(1)
    with open(CONFIG_FILE) as f:
        return json.load(f)

def send_alert(subject, body_text, body_html=None):
    cfg = load_config()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = cfg["sender"]
    msg["To"]      = cfg["recipient"]

    msg.attach(MIMEText(body_text, "plain"))
    if body_html:
        msg.attach(MIMEText(body_html, "html"))

    with smtplib.SMTP(cfg["smtp_host"], cfg["smtp_port"]) as server:
        server.ehlo()
        server.starttls()
        server.login(cfg["sender"], cfg["app_password"])
        server.sendmail(cfg["sender"], cfg["recipient"], msg.as_string())

    print(f"Alert sent to {cfg['recipient']}: {subject}")

if __name__ == "__main__":
    # Quick smoke-test: python send_alert.py test
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        send_alert(
            subject="✅ Dashboard alert mailer — test OK",
            body_text="This is a test email from the MentorLearn Cloud Dashboard monitor.",
            body_html="<p>This is a <b>test email</b> from the MentorLearn Cloud Dashboard monitor.</p>"
        )
    else:
        print("Usage: python send_alert.py test")
