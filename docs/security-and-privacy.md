# Security and privacy

## What stays on your machine

| Item | Where | In git? |
|---|---|---|
| Your profile | `config/profile.yaml` | No (ignored) |
| Your sources | `config/sources.yaml` | No (ignored) |
| Secrets (API keys, SMTP password) | `.env` | No (ignored) |
| Tracker and queue | `data/` | No (ignored) |
| CVs and exports | `*.pdf`, `*.docx`, `output/` | No (ignored) |

The repository ships only fictional examples ("Alex Example").

## What is sent, and where

- **To job sources:** an HTTP GET to the public API you named, with the User-Agent `autopilot-starter`. Your profile is **never** sent; filtering and scoring happen locally.
- **To your own mail server:** only if you run `--digest` and configure SMTP, and only to the address you set in `DIGEST_TO`.
- Nothing else leaves your machine. There is no telemetry.

## Safeguards in the code

- A minimum pause between requests that cannot be lowered, and a response size cap.
- A stop on 401, 403 and 429 with a message to try later; no retry loops, no bypassing.
- No browser automation, no form filling, no submission.
- Approval is explicit and per job; `require_approved` raises for anything that is pending, rejected or unknown.
- The read-only API binds to `127.0.0.1` and has no write endpoints.
- Error messages are written for people and do not echo secrets.

## Your responsibilities

- Never commit `.env`, your profile or your CV. Run `git status` before every commit.
- Use an app-specific password for email, never your main password.
- Do not expose `serve` to the internet.
- Respect each job site's terms of use and applicable law.

## Reporting a problem

Open a GitHub issue for ordinary bugs. For anything that could expose private data, describe it without including the data.
