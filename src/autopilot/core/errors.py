"""Error types. Every error message is written to be safe to print: no secrets, no page contents, no personal data."""


class AutopilotError(Exception):
    """Base class for every error this package raises on purpose."""


class ConfigError(AutopilotError):
    """A setting is missing or invalid."""


class ProfileError(AutopilotError):
    """The profile file is missing, unreadable or unusable."""


class SourceError(AutopilotError):
    """A job source could not be read."""


class ApprovalError(AutopilotError):
    """An action was attempted on a job that a person has not approved."""
