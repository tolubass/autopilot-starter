# autopilot-starter

A small, generic starting point for a **human-approved job search assistant**. It shows the basic shape of such a system and leaves the important parts for you to build and tune.

What it does today:

1. **Finds jobs** from a company's public Greenhouse job board (public API, read only).
2. **Scores** each job against a simple profile you write (an example scorer that you are meant to replace).
3. **Queues** the best matches in an **approval queue**. Nothing can be acted on until a person approves it.

What it does **not** do: it does not apply for anything, fill forms, send email or log in anywhere. Those parts are left for you to design, and DOCUMENTATION.md explains what to think about when you do.

## Quick start

```bash
python -m venv venv
venv\Scripts\activate            # on macOS or Linux: source venv/bin/activate
pip install -r requirements.txt

copy config\profile.example.yaml config\profile.yaml     # then edit it with your own details
python -m starter.run --board <greenhouse_board_token>    # for example the part after boards.greenhouse.io/
python -m starter.approval list
python -m starter.approval approve <job_key>
```

Run the tests (no internet needed): `python -m unittest discover -s tests -v`

## What is in the box

| File | Purpose |
|---|---|
| `starter/models.py` | The shape of a job |
| `starter/connectors/` | How to add a job source (one example included) |
| `starter/scoring.py` | A simple example scorer: replace it |
| `starter/cv_parser.py` | A generic CV reader with a built-in check that it found your roles |
| `starter/approval.py` | The human-approval queue |
| `starter/memory_check.py` | A memory check to run before starting heavy work such as a browser |
| `starter/run.py` | Ties it together: find, score, queue |
| `config/profile.example.yaml` | A fictional example profile |

## Your private files

`config/profile.yaml`, `.env`, CVs and everything under `data/` and `output/` are git-ignored. Never commit personal details or passwords.

Read [DOCUMENTATION.md](DOCUMENTATION.md) next: it explains the design, the safety rules and a roadmap of what to build.
