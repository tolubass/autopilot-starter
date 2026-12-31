"""Resume agent: reads a CV into sections and roles (and checks that it did)."""
from autopilot.agents.resume.cv_parser import check_parse, parse_cv

__all__ = ["parse_cv", "check_parse"]
