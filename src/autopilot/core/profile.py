"""Loads and checks the profile. A profile with silently empty lists would make every score 0, so problems are reported in plain words."""
from pathlib import Path

import yaml

from autopilot.core.errors import ProfileError

LIST_KEYS = ("target_titles", "skills", "avoid_title_words", "preferred_locations", "exclude_words", "require_location_words", "exclude_companies")
EXAMPLE_NAME = "Alex Example"


def load(path: str | Path) -> dict:
    p = Path(path)
    if not p.exists():
        raise ProfileError(f"{p} not found. Copy config/profile.example.yaml to config/profile.yaml and edit it.")
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ProfileError(f"{p} is not valid YAML ({type(exc).__name__})") from exc
    if not isinstance(data, dict):
        raise ProfileError(f"{p} must be a list of 'key: value' lines")
    return data


def problems(profile: dict) -> list[str]:
    """Plain-words problems. An empty list means the profile is usable."""
    out = []
    for key in LIST_KEYS:
        if key in profile and not isinstance(profile[key], list):
            out.append(f"'{key}' must be a list")
    if not profile.get("target_titles"):
        out.append("'target_titles' is empty: no job can match your wanted titles")
    if not profile.get("skills"):
        out.append("'skills' is empty: no job can match your skills")
    if profile.get("name") == EXAMPLE_NAME:
        out.append("this is still the example profile: replace it with your own details")
    max_years = profile.get("max_years_required")
    if max_years is not None and not isinstance(max_years, int):
        out.append("'max_years_required' must be a whole number")
    return out
