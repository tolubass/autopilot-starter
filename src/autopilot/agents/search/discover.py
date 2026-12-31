"""Broad search: turns a few keywords into source specs for the public, keyless aggregator feeds (plus Adzuna when you have its free keys).

Company boards (Greenhouse, Lever, ...) can only be read one company at a time. Aggregators gather many employers in one feed, so they are what make a
keyword search such as "data analyst" possible without knowing company names in advance.

The feeds match keywords loosely, so the pipeline also applies a strict title filter (see filters.title_matches) to the results.
"""
import os
from typing import Mapping

MAX_QUERIES = 5          # each keyword costs about three requests; a cap keeps a run polite


def discovery_specs(queries: list[str], country: str | None = None, env: Mapping[str, str] | None = None) -> list[str]:
    env = os.environ if env is None else env
    queries = [q.strip() for q in queries if q and q.strip()][:MAX_QUERIES]
    if not queries:
        raise ValueError("give at least one search keyword, for example: python -m autopilot search \"data analyst\"")
    specs = ["arbeitnow", "remoteok"]                                     # latest-jobs feeds: no keyword parameter, filtered locally
    for q in queries:
        specs += [f"remotive-search:{q}", f"himalayas:{q}", f"jobicy:{q}"]
    if country and env.get("ADZUNA_APP_ID") and env.get("ADZUNA_APP_KEY"):
        specs += [f"adzuna:{country}:{q}" for q in queries]
    return specs
