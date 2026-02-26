import os, json, smtplib
from email.mime.text import MIMEText
import requests

def notify_slack(text: str):
    url = os.getenv("SLACK_WEBHOOK_URL", "").strip()
    if not url:
        return
    requests.post(url, json={"text": text}, timeout=10)

def notify_teams(text: str):
    url = os.getenv("TEAMS_WEBHOOK_URL", "").strip()
    if not url:
        return
    # Teams Incoming Webhook expects a simple card-ish payload
    payload = {"text": text}
    requests.post(url, json=payload, timeout=10)

def notify_email(subject: str, body: str):
    host = os.getenv("SMTP_HOST", "").strip()
    user = os.getenv("SMTP_USER", "").strip()
    pw = os.getenv("SMTP_PASS", "").strip()
    to = os.getenv("EMAIL_TO", "").strip()
    frm = os.getenv("EMAIL_FROM", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))

    if not (host and user and pw and to and frm):
        return

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = frm
    msg["To"] = to

    with smtplib.SMTP(host, port) as s:
        s.starttls()
        s.login(user, pw)
        s.sendmail(frm, [to], msg.as_string())
