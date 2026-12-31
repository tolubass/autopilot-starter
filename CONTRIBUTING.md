# Contributing

## Setup

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -e ".[api,docs]"
make test
```

## Workflow

1. Create a branch from `main`.
2. Make a focused change with tests. A bug fix starts with a failing test.
3. Run `make test` and `make lint` and keep them green.
4. Open a pull request that says what changed and why.

## Standards

- Python 3.11 or newer, type hints on public functions, short docstrings that say *why*.
- One responsibility per module. Agents do not import each other; the orchestrator composes them.
- Pass in dependencies that touch the outside world (network, clock, memory, SMTP) so tests can replace them.
- No network in tests. No real personal data anywhere in the repository, including fixtures and examples.
- Keep the safety properties: the politeness floor, stopping on 401/403/429, explicit approval, a read-only API.

## Adding a connector

See "Extending" in [docs/architecture.md](docs/architecture.md). A connector pull request needs a `parse()` function, a registry entry, a sample payload and tests for a normal and an empty payload.

## Commit messages

Imperative mood, a short first line, details in the body if needed.
