# autopilot-starter

A small, human-approved **job search assistant** written in Python. It reads public job boards, filters and ranks the postings against your profile, remembers what it has already shown you, and puts the best new ones in an **approval queue**. A person decides what happens next. **The program never applies for anything.**

This is a deliberately generic starter: a clean, tested foundation you can read in an afternoon and extend, not a finished product.

## Features

| Layer | What it does |
|---|---|
| Search agent | Eleven connectors (Greenhouse, Lever, Ashby, Workable, Arbeitnow, Remotive, Jobicy, Himalayas, Remote OK, Adzuna, local file) behind one interface, plus a broad keyword `search`. Polite by design: honest User-Agent, enforced pause, size cap. |
| Matching agent | Filters (duplicates, excluded words, location, company, age), advert fact extraction (years, degree, remote, deadline, each with its evidence) and an explainable 0 to 1 score. |
| Resume agent | Reads `.txt`, `.md`, `.docx` and `.pdf`, finds sections, roles and skills, and tells you when it could not. It never invents words. |
| Approval agent | A file-backed queue. Every item starts `pending`. `require_approved()` is the guard any future action must pass. |
| Tracking agent | SQLite record of every job seen, with status history, notes and CSV export. |
| Notification agent | Optional plain-text digest emailed to yourself. |
| Orchestrator | Runs the stages in order. One failing source never stops the others; very low memory stops cleanly; a dry run writes nothing. |
| Interfaces | A command-line tool and an optional read-only HTTP API. |

## Quick start

```bash
git clone https://github.com/tolubass/autopilot-starter.git
cd autopilot-starter
python -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -e ".[api,docs]"

cp config/profile.example.yaml config/profile.yaml     # then edit it
cp config/sources.example.yaml config/sources.yaml     # then edit it
cp .env.example .env                                   # optional: keys, email

python -m autopilot doctor
python -m autopilot search "data analyst" --where remote --dry-run   # broad keyword search, no company names needed
python -m autopilot run --sources-file config/sources.yaml --dry-run
python -m autopilot run --sources-file config/sources.yaml
python -m autopilot queue list
python -m autopilot queue approve <key> --note "checked the advert"
```

Try it with no setup and no network, using the bundled sample file:

```bash
python -m autopilot run --source file:tests/fixtures/jobs_local.json --profile tests/fixtures/profile_test.yaml --dry-run
```

## Commands

| Command | Purpose |
|---|---|
| `search` | Broad keyword search across public job feeds (`--where`, `--country`, `--dry-run`) |
| `run` | Read sources, filter, score, track and queue new jobs (`--dry-run`, `--top`, `--digest`) |
| `queue list / approve / reject` | Review and decide on queued jobs |
| `tracker summary / list / export / status` | The record of everything seen |
| `check-cv` | Report whether a CV's roles and skills were found |
| `doctor` | Check your setup |
| `serve` | Start the read-only API on `127.0.0.1` |

## Project layout

```
src/autopilot/
  core/            config, errors, models, logging, profile checks, memory tiers
  agents/
    search/        connectors, registry, polite HTTP helper
    matching/      filters, advert facts, scoring
    resume/        text extraction and CV parsing
    approval/      the approval queue
    tracking/      SQLite tracker
    notification/  email digest
  orchestrator/    the pipeline
  api/             read-only FastAPI app
  cli.py
tests/
  unit/            one module per area, no network
  integration/     real pipeline, real SQLite, real local web server
  e2e/             the real command line in a subprocess
docs/              architecture, testing, security and privacy, roadmap
```

## Testing

```bash
make test          # unit, integration and end-to-end tests
```

No test touches the internet. See [docs/testing.md](docs/testing.md).

## Documentation

- [DOCUMENTATION.md](DOCUMENTATION.md): the full manual
- [docs/architecture.md](docs/architecture.md): design and data flow
- [docs/testing.md](docs/testing.md): test strategy
- [docs/security-and-privacy.md](docs/security-and-privacy.md): what is and is not stored or sent
- [docs/roadmap.md](docs/roadmap.md): where to take it next
- [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md)

## Responsible use

Use official public job-board APIs, keep the built-in pause, and respect each site's terms. The tool stops when a source answers 401, 403 or 429. It does not bypass logins, CAPTCHAs or rate limits, and it never sends anything to an employer.

## Licence

MIT. See [LICENSE](LICENSE).
