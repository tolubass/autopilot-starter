"""Search agent: reads job listings from public sources and returns them as Job objects."""
from autopilot.agents.search.registry import KNOWN_TYPES, build

__all__ = ["build", "KNOWN_TYPES"]
