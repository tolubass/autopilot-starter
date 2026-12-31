"""Turns a short source text into a connector, so sources can be listed in a config file or on the command line.

    greenhouse:<board_token>      lever:<company>      ashby:<board>      workable:<account>
    arbeitnow                     remotive           remotive:<category>
    adzuna:<country>:<what>:<where>      (needs ADZUNA_APP_ID and ADZUNA_APP_KEY in .env)

To add your own connector: write the class, then add one line to BUILDERS below.
"""
from starter.connectors.adzuna_api import AdzunaApi
from starter.connectors.arbeitnow_public import ArbeitnowPublic
from starter.connectors.ashby_public import AshbyPublic
from starter.connectors.greenhouse_public import GreenhousePublic
from starter.connectors.lever_public import LeverPublic
from starter.connectors.remotive_public import RemotivePublic
from starter.connectors.workable_public import WorkablePublic

BUILDERS = {
    "greenhouse": lambda a: GreenhousePublic(a[0]),
    "lever": lambda a: LeverPublic(a[0]),
    "ashby": lambda a: AshbyPublic(a[0]),
    "workable": lambda a: WorkablePublic(a[0]),
    "arbeitnow": lambda a: ArbeitnowPublic(),
    "remotive": lambda a: RemotivePublic(a[0] if a else None),
    "adzuna": lambda a: AdzunaApi(a[0], a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else ""),
}
NEEDS_ARGUMENT = {"greenhouse", "lever", "ashby", "workable", "adzuna"}


def build(spec: str):
    kind, *args = [p.strip() for p in spec.split(":")]
    if kind not in BUILDERS:
        raise ValueError(f"unknown source type '{kind}'. Known types: {', '.join(sorted(BUILDERS))}")
    if kind in NEEDS_ARGUMENT and (not args or not args[0]):
        raise ValueError(f"'{kind}' needs a name, for example {kind}:<name>")
    return BUILDERS[kind](args)
