"""
Cloud Dashboard update alert mailer.
Sends via the locally installed Outlook desktop app using PowerShell COM automation.
No password or SMTP config needed — uses your already-logged-in Outlook session.

Recipient is read from email_config.json:
{
  "recipient": "nivmedan@gmail.com"
}
"""

import json, sys, os, subprocess, textwrap

SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "email_config.json")

def load_recipient():
    if not os.path.exists(CONFIG_FILE):
        return "nivmedan@gmail.com"
    with open(CONFIG_FILE) as f:
        return json.load(f).get("recipient", "nivmedan@gmail.com")

def send_alert(subject, body_text, body_html=None):
    recipient = load_recipient()
    html_body = body_html or f"<pre>{body_text}</pre>"

    # Escape single quotes for PowerShell string embedding
    def ps_esc(s):
        return s.replace("'", "''")

    ps_script = textwrap.dedent(f"""
        $outlook = New-Object -ComObject Outlook.Application
        $mail = $outlook.CreateItem(0)
        $mail.Subject  = '{ps_esc(subject)}'
        $mail.To       = '{ps_esc(recipient)}'
        $mail.HTMLBody = '{ps_esc(html_body)}'
        $mail.Send()
        Write-Host "Sent OK"
    """)

    result = subprocess.run(
        ["powershell", "-NonInteractive", "-Command", ps_script],
        capture_output=True, text=True
    )

    if result.returncode != 0 or "Sent OK" not in result.stdout:
        raise RuntimeError(
            f"PowerShell send failed (exit {result.returncode}):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )

    print(f"Alert sent to {recipient}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        send_alert(
            subject="✅ Dashboard alert mailer — test OK",
            body_text="This is a test email from the MentorLearn Cloud Dashboard monitor.",
            body_html="<p>This is a <b>test email</b> from the MentorLearn Cloud Dashboard monitor.</p>"
        )
    else:
        print("Usage: python send_alert.py test")
