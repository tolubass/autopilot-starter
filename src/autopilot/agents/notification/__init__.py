"""Notification agent: builds a digest of new matches and, if you configured SMTP, emails it to yourself."""
from autopilot.agents.notification.digest import build_digest, send_digest

__all__ = ["build_digest", "send_digest"]
