# Roadmap

Ideas for taking the starter further. None of these exist yet.

**Search**
- More public sources, each with a parser test and a sample payload.
- Per-source caching with `ETag` or `If-Modified-Since`.

**Matching**
- Optional semantic similarity as a second signal next to the word rules.
- A configurable scoring file instead of constants in code.

**Resume**
- Per-job tailoring that reorders and selects from the CV, never inventing content, with a diff view.

**Approval and tracking**
- Reminders for pending items.
- A small local web page to review the queue (still read-only for the network, with changes made through the CLI).

**Engineering**
- Type checking in CI, coverage reporting, a release workflow.
- A plugin entry point so connectors can live in separate packages.

Anything that acts on a job after approval must call `ApprovalQueue.require_approved` first and must include a test proving it refuses unapproved items.
