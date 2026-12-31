# autopilot-starter: Technical Documentation

Version 0.4.0

## Contents

1. [Overview](#1-overview)
2. [Scope and non-goals](#2-scope-and-non-goals)
3. [Installation](#3-installation)
4. [Configuration](#4-configuration)
5. [Command-line reference](#5-command-line-reference)
6. [System design](#6-system-design)
7. [Search agent and connectors](#7-search-agent-and-connectors)
8. [Matching agent](#8-matching-agent)
9. [Resume agent](#9-resume-agent)
10. [Approval agent](#10-approval-agent)
11. [Tracking agent](#11-tracking-agent)
12. [Notification agent](#12-notification-agent)
13. [Orchestrator](#13-orchestrator)
14. [HTTP API](#14-http-api)
15. [Testing](#15-testing)
16. [Deployment](#16-deployment)
17. [Security and privacy](#17-security-and-privacy)
18. [Troubleshooting](#18-troubleshooting)
19. [Extending the project](#19-extending-the-project)
20. [Glossary](#20-glossary)

---

## 1. Overview

`autopilot-starter` is a job search assistant built around one principle: **the machine finds and ranks, the human decides.** It gathers postings from public job-board APIs, removes the ones that do not fit, scores the rest against a profile you write, records everything it has seen, and places the best new postings in an approval queue.

The program stops at the queue. It contains no code that contacts an employer, fills a form or sends an application.

Typical session:

```
python -m autopilot search "data analyst" --where remote   # broad keyword search, no company names needed
python -m autopilot run --sources-file config/sources.yaml   # or read the company boards you list
python -m autopilot queue list --state pending                # review
python -m autopilot queue approve <key> --note "..."          # decide
python -m autopilot tracker status <key> applied              # record what you did by hand
```

## 2. Scope and non-goals

| In scope | Not in scope |
|---|---|
| Reading public job APIs politely | Scraping pages that forbid it |
| Filtering, extracting facts, explainable scoring | Opaque or learned ranking |
| Parsing a CV to check it is readable | Rewriting or inventing CV content |
| A durable approval queue and a record of what was seen | Submitting applications |
| A read-only dashboard API | Write access over HTTP |

## 3. Installation

Requirements: Python 3.11 or newer.

```bash
git clone https://github.com/tolubass/autopilot-starter.git
cd autopilot-starter
python -m venv venv
source venv/bin/activate               # Windows: venv\Scripts\activate
pip install -e .                        # core: PyYAML, psutil
pip install -e ".[api]"                 # adds FastAPI, uvicorn, httpx
pip install -e ".[docs]"                # adds pypdf and python-docx for CV files
pip install -e ".[api,docs]"            # everything
python -m autopilot doctor              # verify the setup
```

Without installing, the package can be run from the repository root with `PYTHONPATH=src`.

## 4. Configuration

### 4.1 Profile (`config/profile.yaml`)

Copy `config/profile.example.yaml` (a fictional person) and replace the values. The file is git-ignored.

| Key | Type | Used by | Meaning |
|---|---|---|---|
| `target_titles` | list | scoring | A title containing any of these scores higher. **Required.** |
| `skills` | list | scoring | Whole words looked for in the title and description. **Required.** |
| `avoid_title_words` | list | scoring | A title containing any of these scores 0. |
| `preferred_locations` | list | scoring | Small bonus when the location matches. Empty means any. |
| `exclude_words` | list | filters | Drop a job whose title or description contains any. |
| `require_location_words` | list | filters | If not empty, the location must contain one. |
| `exclude_companies` | list | filters | Companies you never want to see. |
| `max_age_days` | int | filters | Drop jobs older than this. Jobs with no date are kept. |
| `max_years_required` | int | scoring | Lower the score of adverts asking for more years than this. |

`python -m autopilot doctor` validates the file and reports problems, including leaving the example name in place.

### 4.2 Sources (`config/sources.yaml`)

A `sources:` list of spec strings. See section 7 for the formats.

### 4.3 Environment (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `AUTOPILOT_DATA_DIR` | `data` | Where the tracker and queue live |
| `AUTOPILOT_PAUSE_SECONDS` | `2.0` | Pause after every request. Values below `1.0` are refused. |
| `AUTOPILOT_TIMEOUT_SECONDS` | `20` | Per-request timeout |
| `AUTOPILOT_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `AUTOPILOT_ASSUME_FREE_GB` | unset | Override the memory reading (containers, tests) |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | unset | Needed only for `adzuna:` sources |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `DIGEST_TO` | unset | Needed only for `--digest` |

Values already present in the real environment are never overridden by `.env`.

## 5. Command-line reference

```
python -m autopilot [--version] <command> [options]
```

| Command | Options | Description |
|---|---|---|
| `search KEYWORD...` | `--where WORD...`, `--country CC`, `--profile FILE`, `--top N` (10), `--dry-run`, `--digest` | Broad keyword search across the public aggregator feeds (section 7.1) |
| `run` | `--source SPEC` (repeatable), `--sources-file FILE`, `--profile FILE`, `--top N` (10), `--dry-run`, `--digest` | Run the pipeline |
| `queue list` | `--state pending\|approved\|rejected` | Show queued jobs and counts |
| `queue approve KEY` / `reject KEY` | `--note TEXT` | Record your decision |
| `tracker summary` | | Counts per status |
| `tracker list` | `--status STATUS` | List tracked jobs |
| `tracker export FILE.csv` | | Write all tracked jobs to CSV |
| `tracker status KEY STATUS` | `--note TEXT` | Change a job's status |
| `check-cv FILE` | | Parse a `.txt`, `.md`, `.docx` or `.pdf` and report what was found. Exit code 1 if something looks wrong. |
| `doctor` | `--profile FILE` | Check Python, memory, dependencies, folders and profile |
| `serve` | `--port N` (8000) | Start the read-only API |

Exit codes: `0` success, `1` a handled error (a plain `error: ...` message, never a traceback), `2` a usage mistake.

Tracker statuses: `seen`, `queued`, `applied`, `skipped`, `interview`, `offer`, `rejected`.

## 6. System design

```
src/autopilot/
  core/            models, config, errors, logging, profile, memory
  agents/          search, matching, resume, approval, tracking, notification
  orchestrator/    pipeline
  api/             read-only FastAPI app
  cli.py
```

Each agent has one job and takes its collaborators as arguments. Agents never import each other; the orchestrator and the interfaces compose them. See [docs/architecture.md](docs/architecture.md) for the diagram and design decisions.

### Data model

`Job`: `source`, `job_id`, `title`, `company`, `location`, `url`, `description`, `posted`, `extra`. `Job.key` is `source:job_id` and is the identity used by the tracker and the queue.

`ScoredJob`: a `Job`, a `score` from 0 to 1, and a list of human-readable `reasons`.

## 7. Search agent and connectors

All connectors implement `name` and `fetch() -> list[Job]`. Each has a pure `parse(payload)` function.

| Spec | Source | Notes |
|---|---|---|
| `greenhouse:<board_token>` | Greenhouse job board API | token is the last part of the board URL |
| `lever:<company>` | Lever postings API | |
| `ashby:<board>` | Ashby public job board API | unlisted jobs are skipped |
| `workable:<account>` | Workable public widget API | |
| `arbeitnow` | Arbeitnow job board API | |
| `remotive` or `remotive:<category>` | Remotive remote jobs API | |
| `adzuna:<country>:<what>:<where>` | Adzuna search API | needs free API keys |
| `remotive-search:<keyword>` | Remotive keyword search | |
| `jobicy` or `jobicy:<keyword>` | Jobicy remote jobs feed | credit Jobicy and link to the job |
| `himalayas` or `himalayas:<keyword>` | Himalayas remote jobs API | credit Himalayas and link to the job |
| `remoteok` | Remote OK feed | link back to Remote OK and name it as the source |
| `file:<path>` | a local JSON file | useful for demos and tests |

The HTTP helper (`agents/search/http.py`) always sends an honest `User-Agent`, pauses after every request including failed ones, caps response size, and converts failures to `SourceError` with a safe message. A 401, 403 or 429 produces a "stop and try later" message; there are no retry loops.

### 7.1 Broad search

Company boards can only be read one company at a time. To search by keyword without knowing company names, use:

```bash
python -m autopilot search "data analyst" "statistician" --where remote europe --top 15
python -m autopilot search "data analyst" --dry-run          # look first, save nothing
```

What it does: for each keyword (up to 5) it queries the keyword-capable feeds (Remotive, Himalayas, Jobicy) and also reads the latest-jobs feeds (Arbeitnow, Remote OK), plus Adzuna if you pass `--country` and have its free keys. Results then go through the normal pipeline: strict title filter, duplicate removal, optional `--where` location words, scoring (using `config/profile.yaml` if it exists, otherwise your keywords alone), queue.

A search makes roughly 3 requests per keyword plus 2, each followed by the enforced pause, so expect 20 to 40 seconds. Run it once or twice a day, not in a loop. Remotive in particular asks users to keep requests to a handful per day.

Limits to be aware of: these feeds mostly list remote and European roles and are not the whole internet; `--where` matches the text of the location field, which is sometimes a country and sometimes "Worldwide" or "Remote", so try several words; a quiet result for a niche keyword is normal.

Feed terms: Remotive, Himalayas, Jobicy and Remote OK ask users to credit them and link back to the original listing. Every result keeps its original link and the source name; keep both if you show or share results.

## 8. Matching agent

**Filters** run before scoring and report a count per reason: `duplicate` (same link, or same title and company), `excluded word`, `not relevant`, `location`, `company`, `too old`.

**Title relevance** (`require_title_phrases`, used by `search`): a job is kept only if its title contains every whole word of at least one of your keywords. Feeds match loosely, so this removes unrelated results. The drop reason is `not relevant`.

**Advert facts** (`advert_facts.extract`) pull out the years of experience asked for, the highest degree mentioned, whether the role is remote or on-site, and any deadline text. Every fact carries its `evidence`, the exact text it came from, so a wrong extraction is easy to spot.

**Scoring** (`scoring.score_job`) returns a number from 0 to 1 and the reasons for it. Title match, skill coverage and location preference contribute; a title with an avoid word scores 0; an advert asking for more years than `max_years_required` is penalised. The weights in the starter are illustrative and live in one place so you can change them. Matching uses whole words, so `python` does not match `pythonic`.

## 9. Resume agent

`extract_text` reads `.txt`, `.md`, `.docx` (needs `python-docx`) and `.pdf` (needs `pypdf`). `parse_cv` splits the text into sections, finds roles (title, start, end, employer, bullets) and skills. `check_parse` returns a list of problems, for example "0 roles found", so an unreadable CV is reported rather than silently producing an empty result. The parser only rearranges words that are in the CV.

## 10. Approval agent

`ApprovalQueue` is a JSON file with atomic writes. Items are `pending`, `approved` or `rejected`.

- New items always start `pending`.
- `is_approved(key)` is true only for an explicit approval.
- `require_approved(key)` raises `ApprovalError` for pending, rejected and unknown items. Any future action on a job must call it first.
- Re-adding an existing key is ignored, so a decision is never overwritten by a later run.

## 11. Tracking agent

`Tracker` is a SQLite database. `record` is idempotent; `set_status` validates the status and keeps the previous note when none is given; `counts`, `list_jobs` and `export_csv` read it back. Use `Path(":memory:")` for a throw-away database.

## 12. Notification agent

`build_digest` creates a plain-text subject and body that states plainly that nothing has been applied for. `send_digest` sends it to the address in `DIGEST_TO` over SMTP with STARTTLS. The password is read from the environment and is never written into the message.

## 13. Orchestrator

`Pipeline(profile, connectors, tracker, queue, top, dry_run).run()` performs: read every source, filter, score, drop what the tracker already knows, take the best `top`, then record and queue them. It returns a `RunReport` with the memory tier, per-source counts and errors, drop counts and the queued jobs.

Guarantees: a failing source never stops the others; RED memory (under 0.5 GB free) stops cleanly before any work; a dry run writes nothing; repeating a run queues nothing twice.

## 14. HTTP API

Optional (`pip install -e ".[api]"`, then `python -m autopilot serve`). Binds to `127.0.0.1` only.

| Endpoint | Returns |
|---|---|
| `GET /health` | `{"status": "ok", "version": ...}` |
| `GET /queue?state=pending` | queued items; `422` for an invalid state |
| `GET /tracker/summary` | counts per status |

There are no write endpoints. POST, PUT, PATCH and DELETE are refused.

## 15. Testing

```bash
make test
```

The suite has unit, integration and end-to-end levels, uses only the standard library's `unittest`, and never touches the internet. See [docs/testing.md](docs/testing.md).

## 16. Deployment

A `Dockerfile` and `docker-compose.yml` are provided. The container runs the same CLI; mount a volume for `data/` and pass secrets with an env file, never baked into the image. On a schedule (cron, Task Scheduler), run `python -m autopilot run --sources-file config/sources.yaml --digest`; the approval step stays manual.

Continuous integration (`.github/workflows/ci.yml`) runs the suite on Python 3.11, 3.12 and 3.13.

## 17. Security and privacy

Your profile, CV, sources, secrets and data are git-ignored and stay on your machine. Job sources receive only a plain GET; your profile is never sent. See [docs/security-and-privacy.md](docs/security-and-privacy.md).

## 18. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `error: profile not found` | Copy `config/profile.example.yaml` to `config/profile.yaml` |
| `skipped (HTTP 404)` | The board token or company name is wrong; check the careers URL |
| `skipped (HTTP 403 ... stop and try later)` | The source is refusing you. Wait; do not retry in a loop. |
| `memory is very low` | Less than 0.5 GB free. Close some of your own programs, then retry. |
| `0 roles found` from `check-cv` | The CV uses an unusual layout. Use plain section headings (Experience, Skills) and a `Title  Month Year - Month Year` line per role. |
| `pause ... polite` error | `AUTOPILOT_PAUSE_SECONDS` is below 1.0; the floor is intentional. |
| API tests skipped | Install the extra: `pip install -e ".[api]"` |

## 19. Extending the project

See [docs/architecture.md](docs/architecture.md#extending) and [CONTRIBUTING.md](CONTRIBUTING.md). The ideas in [docs/roadmap.md](docs/roadmap.md) are good places to start.

## 20. Glossary

- **Connector:** code that reads one kind of job source and returns `Job` objects.
- **Spec:** a one-line source description such as `greenhouse:acme`.
- **Dry run:** a run that reads and scores but saves nothing.
- **Approval queue:** the list of jobs waiting for a person's decision.
- **Evidence:** the exact text an extracted fact came from.
- **Memory tier:** GREEN (1.5 GB free or more), YELLOW (0.8 to 1.5), ORANGE (0.5 to 0.8), RED (below 0.5).
