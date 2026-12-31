"""Memory check for small laptops. Browser automation can use a lot of memory, so check before you start one.

Tiers by free memory: GREEN at 1.5 GB or more, YELLOW 0.8 to 1.5, ORANGE 0.5 to 0.8, RED below 0.5. The helper only READS memory: it never closes programs.
"""
from typing import Optional

try:
    import psutil
except ImportError:          # the starter still works without it; the tier is then UNKNOWN
    psutil = None


def free_gb() -> Optional[float]:
    if psutil is None:
        return None
    return psutil.virtual_memory().available / (1024 ** 3)


def tier_of(gb: Optional[float]) -> str:
    if gb is None:
        return "UNKNOWN"
    if gb >= 1.5:
        return "GREEN"
    if gb >= 0.8:
        return "YELLOW"
    if gb >= 0.5:
        return "ORANGE"
    return "RED"


def can_start_browser(gb: Optional[float] = None, floor_gb: float = 1.2) -> bool:
    """Unknown memory counts as 'no' (the safe side)."""
    gb = free_gb() if gb is None else gb
    return gb is not None and gb >= floor_gb


if __name__ == "__main__":
    g = free_gb()
    print(f"free memory: {g:.2f} GB, tier {tier_of(g)}" if g is not None else "memory unknown (install psutil)")
