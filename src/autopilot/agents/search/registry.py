"""Turns a short source text into a connector, so sources can be listed in a config file or on the command line.

    greenhouse:<board_token>   lever:<company>   ashby:<board>   workable:<account>
    arbeitnow                  remotive          remotive:<category>      remotive-search:<keyword>
    jobicy  jobicy:<keyword>   himalayas  himalayas:<keyword>   remoteok      (keyless remote-job feeds)
    adzuna:<country>:<what>:<where>      (needs ADZUNA_APP_ID and ADZUNA_APP_KEY in .env)
    file:<path>                          (a local JSON file: demos and tests)

To add your own connector: write the class, then add one line to BUILDERS below.
"""
from autopilot.agents.search.connectors.adzuna import AdzunaConnector
from autopilot.agents.search.connectors.arbeitnow import ArbeitnowConnector
from autopilot.agents.search.connectors.ashby import AshbyConnector
from autopilot.agents.search.connectors.greenhouse import GreenhouseConnector
from autopilot.agents.search.connectors.himalayas import HimalayasConnector
from autopilot.agents.search.connectors.jobicy import JobicyConnector
from autopilot.agents.search.connectors.lever import LeverConnector
from autopilot.agents.search.connectors.local_file import LocalFileConnector
from autopilot.agents.search.connectors.remoteok import RemoteOkConnector
from autopilot.agents.search.connectors.remotive import RemotiveConnector
from autopilot.agents.search.connectors.workable import WorkableConnector

BUILDERS = {
    "greenhouse": lambda a, p: GreenhouseConnector(a[0], p),
    "lever": lambda a, p: LeverConnector(a[0], p),
    "ashby": lambda a, p: AshbyConnector(a[0], p),
    "workable": lambda a, p: WorkableConnector(a[0], p),
    "arbeitnow": lambda a, p: ArbeitnowConnector(pause_seconds=p),
    "remotive": lambda a, p: RemotiveConnector(a[0] if a else None, p),
    "remotive-search": lambda a, p: RemotiveConnector(None, p, search=":".join(a)),
    "jobicy": lambda a, p: JobicyConnector(a[0] if a else None, p),
    "himalayas": lambda a, p: HimalayasConnector(a[0] if a else None, p),
    "remoteok": lambda a, p: RemoteOkConnector(p),
    "adzuna": lambda a, p: AdzunaConnector(a[0], a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else "", pause_seconds=p),
    "file": lambda a, p: LocalFileConnector(":".join(a)),
}
NEEDS_ARGUMENT = {"greenhouse", "lever", "ashby", "workable", "adzuna", "file", "remotive-search"}
KNOWN_TYPES = tuple(sorted(BUILDERS))


def build(spec: str, pause_seconds: float = 2.0):
    """spec examples: 'greenhouse:acme', 'arbeitnow', 'adzuna:gb:analyst:london', 'file:tests/fixtures/jobs_local.json'."""
    kind, _, rest = spec.strip().partition(":")
    kind = kind.strip().lower()
    if kind not in BUILDERS:
        raise ValueError(f"unknown source type '{kind}'. Known types: {', '.join(KNOWN_TYPES)}")
    args = [p.strip() for p in rest.split(":")] if rest else []
    if kind in NEEDS_ARGUMENT and (not args or not args[0]):
        raise ValueError(f"'{kind}' needs a name, for example {kind}:<name>")
    return BUILDERS[kind](args, pause_seconds)
