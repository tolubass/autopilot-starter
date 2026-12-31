"""The starter pipeline: discover -> score -> put the best into the approval queue.

    python -m starter.run --board <greenhouse_board_token> [--profile config/profile.yaml] [--top 10]

It does NOT apply for anything. Applying is the part you build yourself, behind the approval queue (see DOCUMENTATION.md).
"""
import argparse
import sys
from pathlib import Path

import yaml

from starter import approval, memory_check
from starter.connectors.greenhouse_public import GreenhousePublic
from starter.scoring import rank


def load_profile(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"{path} not found. Copy config/profile.example.yaml to config/profile.yaml and edit it.")
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--board", required=True, help="a company's Greenhouse board token (from boards.greenhouse.io/<token>)")
    ap.add_argument("--profile", default="config/profile.yaml")
    ap.add_argument("--top", type=int, default=10)
    args = ap.parse_args(argv)
    tier = memory_check.tier_of(memory_check.free_gb())
    print(f"memory tier: {tier}")
    if tier == "RED":
        print("memory is very low: stopping before doing any work")
        return 0
    profile = load_profile(args.profile)
    jobs = GreenhousePublic(args.board).fetch()
    ranked = rank(jobs, profile)[: args.top]
    print(f"{len(jobs)} jobs read, {len(ranked)} above the score threshold")
    for s in ranked:
        added = approval.add(f"{s.job.source}:{s.job.job_id}", s.job.title, s.job.company, s.job.url, s.score)
        print(f"{s.score:.2f}  {s.job.title}  ({s.job.location})  {'queued' if added else 'already queued'}\n      {'; '.join(s.reasons)}")
    print("\nNothing was applied for. Review the queue with: python -m starter.approval list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
