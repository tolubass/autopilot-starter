"""Runtime settings, read from environment variables (and therefore from your private .env file when you load it).

    AUTOPILOT_DATA_DIR         where the tracker and the approval queue are stored (default: data)
    AUTOPILOT_PAUSE_SECONDS    pause after every request to a job source (default 2.0, minimum 1.0)
    AUTOPILOT_TIMEOUT_SECONDS  how long to wait for a source (default 20)
    AUTOPILOT_LOG_LEVEL        DEBUG, INFO, WARNING or ERROR (default INFO)

The minimum pause is a deliberate design choice: this tool is a guest on other people's servers, so it cannot be configured to hammer them.
"""
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from autopilot.core.errors import ConfigError

MIN_PAUSE_SECONDS = 1.0
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


@dataclass(frozen=True)
class Settings:
    data_dir: Path = Path("data")
    pause_seconds: float = 2.0
    timeout_seconds: float = 20.0
    log_level: str = "INFO"

    @property
    def tracker_path(self) -> Path:
        return self.data_dir / "tracker.db"

    @property
    def queue_path(self) -> Path:
        return self.data_dir / "approval_queue.json"

    @classmethod
    def from_env(cls, env: Optional[Mapping[str, str]] = None) -> "Settings":
        env = os.environ if env is None else env
        try:
            pause = float(env.get("AUTOPILOT_PAUSE_SECONDS", cls.pause_seconds))
            timeout = float(env.get("AUTOPILOT_TIMEOUT_SECONDS", cls.timeout_seconds))
        except ValueError as exc:
            raise ConfigError("AUTOPILOT_PAUSE_SECONDS and AUTOPILOT_TIMEOUT_SECONDS must be numbers") from exc
        level = env.get("AUTOPILOT_LOG_LEVEL", cls.log_level).upper()
        if pause < MIN_PAUSE_SECONDS:
            raise ConfigError(f"AUTOPILOT_PAUSE_SECONDS must be at least {MIN_PAUSE_SECONDS}: be polite to the sites you read")
        if timeout <= 0:
            raise ConfigError("AUTOPILOT_TIMEOUT_SECONDS must be greater than 0")
        if level not in LOG_LEVELS:
            raise ConfigError(f"AUTOPILOT_LOG_LEVEL must be one of {', '.join(LOG_LEVELS)}")
        return cls(data_dir=Path(env.get("AUTOPILOT_DATA_DIR", "data")), pause_seconds=pause, timeout_seconds=timeout, log_level=level)
