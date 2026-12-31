# Testing

```bash
make test                                    # or: python -m unittest discover -s tests -t . -v
python -m unittest tests.unit.test_matching  # one module
```

The suite uses the standard library's `unittest`, so it needs no extra tools. Tests that need the optional API extra skip themselves if it is not installed.

## Levels

| Level | Folder | What is real | What is faked |
|---|---|---|---|
| Unit | `tests/unit/` | the code under test | network (patched), SMTP (mock), clock (passed in) |
| Integration | `tests/integration/` | pipeline, SQLite tracker, queue file, a **local HTTP server**, FastAPI test client | source connectors (fake or sample file) |
| End to end | `tests/e2e/` | the real command line in a subprocess, in a throw-away folder | the source (a sample file) |

## What is covered

- **Core:** model defaults, settings validation including the politeness floor, error hierarchy, profile problems, memory tier boundaries, logging idempotence.
- **Search:** every connector's parser against a sample payload, empty and malformed payloads, the registry, the HTTP helper (headers, pausing even after failure, 403/429 guidance, size cap, bad JSON), a real local server.
- **Matching:** each filter and its drop count, deduplication, age rules, fact extraction with evidence, score arithmetic, penalties, ranking and ties.
- **Resume:** section and role parsing, wrapped bullets, unreadable CVs reported rather than hidden, the parser never inventing words, optional `.docx` and `.pdf` support.
- **Approval:** pending by default, only explicit approval counts, withdrawal on rejection, corrupt-file tolerance, atomic writes.
- **Tracking:** deduplication, status changes, notes, CSV export, persistence.
- **Notification:** digest text, SMTP login and recipient, no secret in the message.
- **Pipeline:** repeat runs, dry runs, one source failing, low memory, `--top`, cross-source duplicates, nothing auto-approved.
- **CLI:** the complete flow of run, queue approve, tracker status and export; plain error messages instead of tracebacks; `.env` handling.
- **API:** every endpoint, validation, and proof that write methods are refused.

## Rules for new tests

1. No test may use the internet. Use a sample payload, a patched opener or the local server.
2. No test may depend on the machine's free memory or today's date: pass them in, or set `AUTOPILOT_ASSUME_FREE_GB`.
3. Each test creates its own temporary folder.
4. Test behaviour, including the unhappy path. A parser test should include an empty payload.
5. Never put real names, emails or CVs in fixtures. Use fictional data.
