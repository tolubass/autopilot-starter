"""Memory check for small laptops. Browser automation can use a lot of memory, so check before you start one.

Tiers by free memory: GREEN at 1.5 GB or more, YELLOW 0.8 to 1.5, ORANGE 0.5 to 0.8, RED below 0.5. The helpers only READ memory: they never close programs.
"""
import os
from typing import Optional

try:
    import psutil
except ImportError:          # everything still works without psutil; the tier is then UNKNOWN
    psutil = None

GREEN_GB, YELLOW_GB, ORANGE_GB = 1.5, 0.8, 0.5


def free_gb() -> Optional[float]:
    """Free memory in GB. AUTOPILOT_ASSUME_FREE_GB overrides the reading (for containers, where psutil sees the host, and for tests)."""
    override = os.environ.get("AUTOPILOT_ASSUME_FREE_GB")
    if override:
        try:
            return float(override)
        except ValueError:
            pass
    if psutil is None:
        return None
    return psutil.virtual_memory().available / (1024 ** 3)


def tier_of(gb: Optional[float]) -> str:
    if gb is None:
        return "UNKNOWN"
    if gb >= GREEN_GB:
        return "GREEN"
    if gb >= YELLOW_GB:
        return "YELLOW"
    if gb >= ORANGE_GB:
        return "ORANGE"
    return "RED"


def can_start_browser(gb: Optional[float] = None, floor_gb: float = 1.2) -> bool:
    """Unknown memory counts as 'no' (the safe side)."""
    gb = free_gb() if gb is None else gb
    return gb is not None and gb >= floor_gb
