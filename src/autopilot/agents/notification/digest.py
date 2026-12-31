"""A plain-text digest of the best jobs, optionally emailed to YOURSELF.

build_digest() only makes text. send_digest() sends it through an SMTP account you control, using settings from your private .env file:
    SMTP_HOST (for example smtp.gmail.com)   SMTP_PORT (587)   SMTP_USER   SMTP_PASSWORD   DIGEST_TO
For Gmail, SMTP_PASSWORD must be a Google App Password, never your normal password. Never put these in the code or in git.
This sends to the one address in DIGEST_TO and never to anyone else, and it never applies for anything.
"""
import os
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage
from typing import Callable, Mapping

from autopilot.core.errors import ConfigError
from autopilot.core.models import ScoredJob


def build_digest(ranked: list[ScoredJob], title: str = "Job matches", today: date | None = None) -> tuple[str, str]:
    today = today or date.today()
    subject = f"{title}: {len(ranked)} new, {today:%d %b %Y}"
    lines = [f"{len(ranked)} jobs matched your profile. Read each full advert on the employer's page before you decide. Nothing has been applied for.", ""]
    for i, s in enumerate(ranked, 1):
        lines += [f"{i}. {s.job.title}, {s.job.company}", f"   Location: {s.job.location or 'not stated'}   Score: {s.score:.2f}",
                  f"   Why: {'; '.join(s.reasons) or 'n/a'}", f"   {s.job.url}", ""]
    return subject, "\n".join(lines)


def send_digest(subject: str, body: str, env: Mapping[str, str] | None = None, smtp_factory: Callable = smtplib.SMTP) -> None:
    """Sends the digest to DIGEST_TO. `env` and `smtp_factory` can be replaced in tests so no real mail is ever sent."""
    env = os.environ if env is None else env
    host, user, password, to = (env.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "DIGEST_TO"))
    if not all((host, user, password, to)):
        raise ConfigError("set SMTP_HOST, SMTP_USER, SMTP_PASSWORD and DIGEST_TO in your .env file first")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, to, subject
    msg.set_content(body)
    with smtp_factory(host, int(env.get("SMTP_PORT", "587")), timeout=30) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(user, password)
        s.send_message(msg)
