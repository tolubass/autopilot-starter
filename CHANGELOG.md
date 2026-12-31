# Changelog

## 0.4.0

- New `search` command: broad keyword search across public aggregator feeds, no company names needed.
- New connectors: Jobicy, Himalayas, Remote OK; Remotive keyword search.
- New strict title filter (`require_title_phrases`) and drop reason `not relevant`.
- 140 tests.
- Added the MIT licence.

## 0.3.0

- Restructured into an installable `src/autopilot` package with layered agents, an orchestrator, a CLI and a read-only API.
- Added `pyproject.toml`, Makefile, Dockerfile, docker-compose and a GitHub Actions workflow (Python 3.11 to 3.13).
- Test suite grown to 125 tests across unit, integration and end-to-end levels, including a real local HTTP server and the real command line.
- New: advert fact extraction with evidence, an `AUTOPILOT_ASSUME_FREE_GB` override, a `doctor` command, `check-cv` for `.docx` and `.pdf`.
- Fixed: a closing HTML tag before punctuation left a stray space ("Python .").
- Documentation rewritten.

## 0.2.0

- Added Lever, Ashby, Workable, Arbeitnow, Remotive and Adzuna connectors, filters, tracker and digest.

## 0.1.0

- Initial starter: Greenhouse connector, scoring, approval queue.
