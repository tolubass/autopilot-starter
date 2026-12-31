# autopilot-starter

A small, working skeleton for a **human-approved job search assistant**. It finds jobs from public sources, filters and scores them against your profile, remembers what it has shown you, and puts the best new ones in an **approval queue** where nothing happens until you approve it.

It does **not** apply for anything, fill forms, log in anywhere or email anyone but you. That part is left for you to design; [DOCUMENTATION.md](DOCUMENTATION.md) explains how to think about it and gives a full roadmap.

## Quick start

```bash
python -m venv venv
venv\Scripts\activate            # macOS or Linux: source venv/bin/activate
pip install -r requirements.txt

copy config\profile.example.yaml config\profile.yaml     # then edit it with your own details
python -m unittest discover -s tests                      # 30+ tests, no internet needed

python -m starter.run --source greenhouse:<board_token>   # read one company's public job board
python -m starter.approval list
python -m starter.approval approve <job_key>
```

Add more sources with more `--source` flags, or list them in `config/sources.yaml`.

## Job sources included

| Source text | Reads |
|---|---|
| `greenhouse:<token>` | A company's public Greenhouse job board |
| `lever:<company>` | A company's public Lever postings |
| `ashby:<board>` | A company's public Ashby job board |
| `workable:<account>` | A company's public Workable job list |
| `arbeitnow` | The public Arbeitnow job board feed (mostly Europe) |
| `remotive`, `remotive:<category>` | The public Remotive remote-jobs feed (one request per run) |
| `adzuna:<country>:<what>:<where>` | The Adzuna API (needs your own free keys in `.env`) |

All of them use documented public endpoints, read listings only, wait between requests and stop when a site says no.

## What is in the box

| Path | Purpose |
|---|---|
| `starter/run.py` | The pipeline: read, filter, score, track, queue, optional digest email to yourself |
| `starter/connectors/` | The sources above, a polite HTTP helper and a registry. Add your own in minutes |
| `starter/filters.py` | Hard filters and de-duplication |
| `starter/scoring.py` | A simple example scorer (replace it) |
| `starter/tracking.py` | SQLite tracker so you never see or apply to the same job twice |
| `starter/approval.py` | The approval queue (`pending`, `approved`, `rejected`) |
| `starter/notify.py` | Plain-text digest, optionally emailed to yourself |
| `starter/profile.py` | Loads and checks your profile in plain words |
| `starter/cv_parser.py` | A generic CV reader with a check that it found your roles |
| `starter/memory_check.py` | Free-memory tiers, to use before heavy work |
| `config/` | Example profile and example sources (a fictional person, not a real one) |
| `tests/` | Tests for all of the above |

## Your private files

`config/profile.yaml`, `.env`, CVs, and everything under `data/` and `output/` are git-ignored. Never commit personal details or passwords.

## Where to go next

Read [DOCUMENTATION.md](DOCUMENTATION.md): what it is for, how to install and run it, how each part works, how to add a connector, troubleshooting, safety rules, and a roadmap of what to build next.
