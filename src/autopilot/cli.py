"""Command-line interface.

    python -m autopilot run --source greenhouse:<token> [--source ...] | --sources-file config/sources.yaml  [--profile ...] [--top 10] [--dry-run] [--digest]
    python -m autopilot search "data analyst" ["statistician" ...] [--where remote ...] [--country gb] [--profile ...] [--top 10] [--dry-run] [--digest]
    python -m autopilot queue list [--state pending] | approve <key> [--note ...] | reject <key> [--note ...]
    python -m autopilot tracker summary | list [--status queued] | export <file.csv> | status <key> <status> [--note ...]
    python -m autopilot check-cv <cv.txt|.md|.docx|.pdf>
    python -m autopilot doctor
    python -m autopilot serve [--port 8000]
"""
import argparse
import os
import sys
from pathlib import Path

import yaml

from autopilot import __version__
from autopilot.agents.approval import ApprovalQueue
from autopilot.agents.notification import build_digest, send_digest
from autopilot.agents.resume import check_parse, parse_cv
from autopilot.agents.resume.cv_text import extract_text
from autopilot.agents.search import build
from autopilot.agents.search.discover import discovery_specs
from autopilot.agents.tracking import Tracker
from autopilot.core import memory, profile as profile_mod
from autopilot.core.config import Settings
from autopilot.core.errors import AutopilotError
from autopilot.core.logging_setup import setup_logging
from autopilot.orchestrator import Pipeline


def load_env_file(path: str | Path = ".env") -> int:
    """Reads KEY=VALUE lines from a private .env file into the environment (never overriding values already set). Returns how many were set."""
    p, n = Path(path), 0
    if not p.exists():
        return 0
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("\"'")
        if key and value and key not in os.environ:
            os.environ[key] = value
            n += 1
    return n


def read_sources(args) -> list[str]:
    specs = list(args.source or [])
    if args.sources_file:
        data = yaml.safe_load(Path(args.sources_file).read_text(encoding="utf-8")) or {}
        specs += [str(s) for s in data.get("sources", [])]
    if not specs:
        raise AutopilotError("no sources given: use --source greenhouse:<token> (repeatable) or --sources-file config/sources.yaml")
    return specs


def execute(args, settings: Settings, prof: dict, specs: list[str]) -> int:
    connectors = [build(spec, settings.pause_seconds) for spec in specs]
    if args.dry_run:
        report = Pipeline(prof, connectors, None, None, top=args.top, dry_run=True).run()
    else:
        with Tracker(settings.tracker_path) as tracker:
            report = Pipeline(prof, connectors, tracker, ApprovalQueue(settings.queue_path), top=args.top).run()
    print(f"memory tier: {report.memory_tier}")
    if report.stopped_for_memory:
        print("memory is very low: stopped before doing any work. Close some of your own programs and try again.")
        return 0
    for name, n in report.sources_ok.items():
        print(f"{name}: {n} jobs")
    for name, why in report.sources_failed.items():
        print(f"{name}: skipped ({why})")
    dropped = ", ".join(f"{k} {v}" for k, v in report.dropped.items() if v) or "none"
    print(f"{report.jobs_read} jobs read, {report.jobs_kept} after filters (dropped: {dropped}), {report.already_seen} already seen")
    for s in report.queued:
        print(f"{s.score:.2f}  {s.job.title}, {s.job.company}  ({s.job.location})  [{s.job.source}]\n      {'; '.join(s.reasons)}\n      {s.job.url}")
    print(f"\n{len(report.queued)} new job(s) {'found (dry run: nothing saved)' if report.dry_run else 'queued'}. Nothing was applied for.")
    if args.digest and report.queued and not report.dry_run:
        send_digest(*build_digest(report.queued))
        print("digest emailed to yourself")
    return 0


def cmd_run(args, settings: Settings) -> int:
    prof = profile_mod.load(args.profile)
    for p in profile_mod.problems(prof):
        print("profile warning:", p)
    return execute(args, settings, prof, read_sources(args))


def cmd_search(args, settings: Settings) -> int:
    """Broad keyword search across the public aggregator feeds. Uses your profile for scoring if you have one, otherwise just the keywords."""
    path = Path(args.profile)
    prof = profile_mod.load(path) if path.exists() else {}
    prof = dict(prof)
    prof["target_titles"] = list(args.query) + [t for t in prof.get("target_titles", []) if t not in args.query]
    prof["require_title_phrases"] = list(args.query)
    if args.where:
        prof["require_location_words"] = list(args.where)
    specs = discovery_specs(args.query, args.country)
    print(f"searching {len(specs)} feeds for: {', '.join(args.query)}" + (f" (location contains: {', '.join(args.where)})" if args.where else ""))
    code = execute(args, settings, prof, specs)
    print("Jobs come from public feeds (Remotive, Himalayas, Jobicy, Remote OK, Arbeitnow, Adzuna). Open each link to see the original listing.")
    return code


def cmd_queue(args, settings: Settings) -> int:
    q = ApprovalQueue(settings.queue_path)
    if args.action == "list":
        for key, v in q.items(args.state):
            print(f"{v['state']:9} {v['score']:.2f}  {v['company']} | {v['title']}\n          {v['url']}\n          key: {key}")
        print(f"\n{q.stats()}")
        return 0
    q.set_state(args.key, "approved" if args.action == "approve" else "rejected", args.note)
    print(f"{args.key}: {'approved' if args.action == 'approve' else 'rejected'}")
    return 0


def cmd_tracker(args, settings: Settings) -> int:
    with Tracker(settings.tracker_path) as t:
        if args.action == "summary":
            print(t.counts() or "no jobs tracked yet")
        elif args.action == "list":
            for j in t.list_jobs(args.status):
                print(f"{j['status']:10} {j['score']:.2f}  {j['company']} | {j['title']}  [{j['job_key']}]")
        elif args.action == "export":
            print(f"{t.export_csv(args.target)} rows written to {args.target}")
        else:
            t.set_status(args.key, args.value, args.note)
            print(f"{args.key}: {args.value}")
    return 0


def cmd_check_cv(args, settings: Settings) -> int:
    cv = parse_cv(extract_text(args.path))
    print(f"sections: {', '.join(cv['sections'])}\nroles found: {len(cv['roles'])}")
    for r in cv["roles"]:
        print(f"  - {r['title']} ({r['start']} to {r['end']}), {r['employer']}, {len(r['bullets'])} bullets")
    problems = check_parse(cv)
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


def cmd_doctor(args, settings: Settings) -> int:
    import importlib.util as iu
    gb = memory.free_gb()
    print(f"autopilot-starter {__version__} on Python {sys.version.split()[0]}")
    print(f"memory: {memory.tier_of(gb)}" + (f" ({gb:.2f} GB free)" if gb is not None else " (install psutil to see it)"))
    print(f"data folder: {settings.data_dir} ({'exists' if settings.data_dir.exists() else 'will be created on first run'})")
    print(f"pause between requests: {settings.pause_seconds}s, timeout {settings.timeout_seconds}s")
    for label, mod in (("pyyaml", "yaml"), ("psutil", "psutil"), ("fastapi (api extra)", "fastapi"), ("pypdf (docs extra)", "pypdf"), ("python-docx (docs extra)", "docx")):
        print(f"  {label}: {'installed' if iu.find_spec(mod) else 'not installed'}")
    path = Path(args.profile)
    if path.exists():
        issues = profile_mod.problems(profile_mod.load(path))
        print(f"profile: {path} " + ("OK" if not issues else "has problems:"))
        for i in issues:
            print("  -", i)
    else:
        print(f"profile: {path} not found (copy config/profile.example.yaml)")
    return 0


def cmd_serve(args, settings: Settings) -> int:
    try:
        import uvicorn
    except ImportError as exc:
        raise AutopilotError('serving needs uvicorn: pip install "autopilot-starter[api]"') from exc
    from autopilot.api.app import create_app
    uvicorn.run(create_app(settings), host="127.0.0.1", port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="autopilot", description="A human-approved job search assistant. It never applies for anything by itself.")
    ap.add_argument("--version", action="version", version=f"autopilot-starter {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    r = sub.add_parser("run", help="read sources, filter, score, track and queue new jobs")
    r.add_argument("--source", action="append", help="for example greenhouse:<board_token>; repeat for more sources")
    r.add_argument("--sources-file", help="a yaml file with a 'sources:' list")
    r.add_argument("--profile", default="config/profile.yaml")
    r.add_argument("--top", type=int, default=10, help="how many of the best new jobs to queue")
    r.add_argument("--dry-run", action="store_true", help="read and score but save nothing")
    r.add_argument("--digest", action="store_true", help="email the list to yourself (needs SMTP settings in .env)")
    r.set_defaults(func=cmd_run)

    s = sub.add_parser("search", help="broad keyword search across public job feeds")
    s.add_argument("query", nargs="+", help='one or more keywords or phrases, for example "data analyst" "statistician"')
    s.add_argument("--where", nargs="+", help="the location must contain one of these words, for example remote europe")
    s.add_argument("--country", help="two-letter country code for Adzuna (needs its free keys in .env), for example gb")
    s.add_argument("--profile", default="config/profile.yaml", help="optional: used for scoring if the file exists")
    s.add_argument("--top", type=int, default=10)
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--digest", action="store_true")
    s.set_defaults(func=cmd_search)

    q = sub.add_parser("queue", help="look at or decide on queued jobs")
    q.add_argument("action", choices=["list", "approve", "reject"])
    q.add_argument("key", nargs="?")
    q.add_argument("--state", choices=["pending", "approved", "rejected"])
    q.add_argument("--note")
    q.set_defaults(func=cmd_queue)

    t = sub.add_parser("tracker", help="the record of every job seen")
    t.add_argument("action", choices=["summary", "list", "export", "status"])
    t.add_argument("target", nargs="?", help="export: the csv file to write")
    t.add_argument("value", nargs="?", help="status: the new status")
    t.add_argument("--status")
    t.add_argument("--key")
    t.add_argument("--note")
    t.set_defaults(func=cmd_tracker)

    c = sub.add_parser("check-cv", help="read a CV and report whether your roles were found")
    c.add_argument("path")
    c.set_defaults(func=cmd_check_cv)

    d = sub.add_parser("doctor", help="check your setup")
    d.add_argument("--profile", default="config/profile.yaml")
    d.set_defaults(func=cmd_doctor)

    s = sub.add_parser("serve", help="start the read-only dashboard API on 127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(func=cmd_serve)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "queue" and args.action in ("approve", "reject") and not args.key:
        print("error: give the job key, for example: python -m autopilot queue approve <key>")
        return 2
    if args.command == "tracker" and args.action == "status":
        args.key, args.value = args.target, args.value          # tracker status <key> <status>
    try:
        load_env_file()
        settings = Settings.from_env()
        setup_logging(settings.log_level)
        return args.func(args, settings)
    except (AutopilotError, ValueError, KeyError) as exc:
        print(f"error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
