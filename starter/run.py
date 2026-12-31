"""The starter pipeline: discover -> filter -> score -> track -> approval queue (-> optional digest email to yourself).

    python -m starter.run --source greenhouse:<board_token> --source lever:<company> --source arbeitnow
    python -m starter.run --sources-file config/sources.yaml --top 15 --digest

It does NOT apply for anything. Applying is the part you build yourself, behind the approval queue (see DOCUMENTATION.md).
"""
import argparse
import sys
from pathlib import Path

import yaml

from starter import approval, memory_check, notify, profile as profile_mod, tracking
from starter.connectors._http import SourceError
from starter.connectors.registry import build
from starter.filters import apply_filters, job_key
from starter.scoring import rank


def read_sources(args) -> list[str]:
    specs = list(args.source or [])
    if args.sources_file:
        data = yaml.safe_load(Path(args.sources_file).read_text(encoding="utf-8")) or {}
        specs += [str(s) for s in data.get("sources", [])]
    if not specs:
        raise SystemExit("no sources given. Use --source greenhouse:<token> (repeatable) or --sources-file config/sources.yaml")
    return specs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", action="append", help="for example greenhouse:<board_token>; repeat for more sources")
    ap.add_argument("--sources-file", help="a yaml file with a 'sources:' list")
    ap.add_argument("--profile", default="config/profile.yaml")
    ap.add_argument("--top", type=int, default=10, help="how many of the best new jobs to queue")
    ap.add_argument("--digest", action="store_true", help="email the list to yourself (needs SMTP settings in .env)")
    ap.add_argument("--db", default=str(tracking.DEFAULT_DB))
    args = ap.parse_args(argv)

    tier = memory_check.tier_of(memory_check.free_gb())
    print(f"memory tier: {tier}")
    if tier == "RED":
        print("memory is very low: stopping before doing any work")
        return 0
    prof = profile_mod.load(args.profile)
    for p in profile_mod.problems(prof):
        print("profile warning:", p)

    jobs = []
    for spec in read_sources(args):
        try:
            got = build(spec).fetch()
            print(f"{spec}: {len(got)} jobs")
            jobs += got
        except (SourceError, ValueError) as exc:           # one broken source never stops the others
            print(f"{spec}: skipped ({exc})")
    kept, dropped = apply_filters(jobs, prof)
    print(f"{len(jobs)} jobs read, {len(kept)} after filters (dropped: {', '.join(f'{k} {v}' for k, v in dropped.items() if v) or 'none'})")

    conn = tracking.connect(Path(args.db))
    new = [s for s in rank(kept, prof) if not tracking.is_known(conn, job_key(s.job))][: args.top]
    for s in new:
        key = job_key(s.job)
        tracking.record(conn, key, s.job.title, s.job.company, s.job.url, s.score, "queued")
        approval.add(key, s.job.title, s.job.company, s.job.url, s.score)
        print(f"{s.score:.2f}  {s.job.title}, {s.job.company}  ({s.job.location})\n      {'; '.join(s.reasons)}\n      {s.job.url}")
    conn.close()
    print(f"\n{len(new)} new job(s) queued. Nothing was applied for. Review with: python -m starter.approval list")
    if args.digest and new:
        subject, body = notify.build_digest(new)
        notify.send_digest(subject, body)
        print("digest emailed to yourself")
    return 0


if __name__ == "__main__":
    sys.exit(main())
