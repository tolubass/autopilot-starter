"""The pipeline: read sources -> filter -> score -> skip what was already seen -> track -> approval queue.

Design rules:
  - one source failing never stops the others (its error is recorded in the report);
  - a run is safe to repeat: a job that is already tracked is never queued again;
  - a dry run reads and scores but writes nothing (no tracker rows, no queue entries);
  - nothing here applies for anything: the approval queue is the end of this program's responsibility.
"""
import logging
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

from autopilot.agents.approval import ApprovalQueue
from autopilot.agents.matching import apply_filters, rank
from autopilot.agents.tracking import Tracker
from autopilot.core import memory
from autopilot.core.errors import AutopilotError
from autopilot.core.models import ScoredJob

log = logging.getLogger("autopilot.pipeline")


@dataclass
class RunReport:
    memory_tier: str = "UNKNOWN"
    stopped_for_memory: bool = False
    dry_run: bool = False
    sources_ok: dict[str, int] = field(default_factory=dict)        # source name -> number of jobs read
    sources_failed: dict[str, str] = field(default_factory=dict)    # source name -> safe error message
    jobs_read: int = 0
    jobs_kept: int = 0
    dropped: dict[str, int] = field(default_factory=dict)
    already_seen: int = 0
    queued: list[ScoredJob] = field(default_factory=list)


class Pipeline:
    def __init__(self, profile: dict, connectors: Iterable, tracker: Optional[Tracker], queue: Optional[ApprovalQueue], top: int = 10, dry_run: bool = False,
                 free_gb: Callable[[], Optional[float]] = memory.free_gb):
        self.profile, self.connectors, self.tracker, self.queue = profile, list(connectors), tracker, queue
        self.top, self.dry_run, self.free_gb = top, dry_run, free_gb
        if not dry_run and (tracker is None or queue is None):
            raise ValueError("a real run needs a tracker and a queue (use dry_run=True to run without them)")

    def run(self) -> RunReport:
        report = RunReport(dry_run=self.dry_run)
        report.memory_tier = memory.tier_of(self.free_gb())
        if report.memory_tier == "RED":
            report.stopped_for_memory = True
            log.warning("memory is very low: stopping before doing any work")
            return report
        jobs = []
        for c in self.connectors:
            try:
                got = c.fetch()
            except (AutopilotError, ValueError) as exc:              # one broken source never stops the others
                report.sources_failed[c.name] = str(exc)
                log.warning("%s skipped: %s", c.name, exc)
                continue
            report.sources_ok[c.name] = len(got)
            jobs += got
        report.jobs_read = len(jobs)
        kept, report.dropped = apply_filters(jobs, self.profile)
        report.jobs_kept = len(kept)
        ranked = rank(kept, self.profile)
        fresh = [s for s in ranked if self.tracker is None or not self.tracker.is_known(s.job.key)]
        report.already_seen = len(ranked) - len(fresh)
        report.queued = fresh[: self.top]
        if not self.dry_run:
            for s in report.queued:
                self.tracker.record(s.job.key, s.job.title, s.job.company, s.job.url, s.score, "queued")
                self.queue.add(s.job.key, s.job.title, s.job.company, s.job.url, s.score)
        return report
