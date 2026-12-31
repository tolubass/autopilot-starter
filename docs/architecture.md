# Architecture

## Goals

1. **Safe by construction.** The program ends at an approval queue. No code path contacts an employer.
2. **Explainable.** Every score lists its reasons; every extracted fact carries its evidence.
3. **Small and testable.** Each layer has one job, takes its dependencies as arguments, and is tested without the network.
4. **Runs on a modest laptop.** A memory check can stop a run cleanly; there is no browser dependency.

## Data flow

```
sources ──► connectors ──► [Job] ──► filters ──► scoring ──► already seen? ──► tracker + approval queue
 (public     (one per       model     (drop        (0..1 +       (tracker is        (state: pending)
  APIs)       source)                  reasons)     reasons)      the memory)              │
                                                                                          ▼
                                                              a person approves or rejects (CLI)
```

## Layers

| Layer | Package | Responsibility | Depends on |
|---|---|---|---|
| Core | `autopilot.core` | models, settings, errors, profile validation, memory tiers, logging | stdlib, PyYAML, psutil (optional) |
| Search | `autopilot.agents.search` | turn a source spec such as `greenhouse:acme` into `Job` objects | core |
| Matching | `autopilot.agents.matching` | filter, extract facts, score, rank | core |
| Resume | `autopilot.agents.resume` | extract CV text and parse sections, roles and skills | core |
| Approval | `autopilot.agents.approval` | the queue and the `require_approved` guard | core |
| Tracking | `autopilot.agents.tracking` | SQLite record of every job seen | core |
| Notification | `autopilot.agents.notification` | build and send a plain-text digest | core |
| Orchestrator | `autopilot.orchestrator` | run the stages in order and produce a `RunReport` | all agents |
| Interfaces | `autopilot.cli`, `autopilot.api` | user-facing entry points | orchestrator, agents |

Agents never import each other. Only the orchestrator and the interfaces know about more than one agent.

## Key decisions

- **Connectors share one interface** (`name`, `fetch() -> list[Job]`). Each has a pure `parse()` function, so parsing is tested against sample payloads and the network code stays thin.
- **Spec strings** (`greenhouse:acme`) keep configuration to one line per source and are resolved by a registry.
- **Failures are data.** A broken source becomes an entry in `RunReport.sources_failed`; it does not raise through the pipeline.
- **Idempotent runs.** The tracker is the memory: a job already tracked is never queued twice, so a run can be repeated safely.
- **Atomic writes.** The queue is written to a temporary file and renamed, so a crash cannot leave half a file.
- **The politeness floor is not configurable downward.** `AUTOPILOT_PAUSE_SECONDS` below 1.0 is refused.
- **The API is read-only.** There are no write endpoints; approvals happen at the command line.
- **Dependencies are injected** (`free_gb`, `smtp_factory`, `env`, `today`), which is what makes the suite fast and deterministic.

## Extending

- **A new source:** add `connectors/<name>.py` with `parse()` and a class exposing `name` and `fetch()`, register it in `registry.py`, add a sample payload under `tests/fixtures/` and a parser test.
- **A new filter:** add a rule and a drop reason in `matching/filters.py`, then a unit test.
- **A new stage after approval:** it must call `ApprovalQueue.require_approved(key)` first. Add a test that proves it refuses unapproved items.
