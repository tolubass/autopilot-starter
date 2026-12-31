"""One place to configure logging. Messages must never contain secrets, CV text or page contents: log counts, names of sources and reasons only."""
import logging

FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def setup_logging(level: str = "INFO") -> logging.Logger:
    root = logging.getLogger("autopilot")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not any(getattr(h, "_autopilot", False) for h in root.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(FORMAT))
        handler._autopilot = True  # marks our handler so repeated calls do not add duplicates
        root.addHandler(handler)
    return root
