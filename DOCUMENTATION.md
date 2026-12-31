# autopilot-starter: full documentation

This document explains what the starter is for, how to install and run it, how every part works, how to extend it, and what is left for you to build. Read it from top to bottom once; later you can jump to a section.

Contents
1. What this is, and what it is not
2. What you need
3. Install and first run
4. Configuration (profile, sources, .env)
5. How it works (architecture)
6. The connectors (job sources)
7. The other building blocks
8. Everyday use
9. Running it on a schedule
10. Testing
11. Safety and ethics rules
12. Troubleshooting
13. Frequently asked questions
14. What you still need to build (roadmap)
15. Suggested build order
16. Glossary
17. Publishing your own version safely

---

## 1. What this is, and what it is not

**What it is.** A small, working skeleton of a *human-approved job search assistant*. Each time you run it, it:

1. reads job listings from the sources you choose (public job boards and public company job feeds);
2. removes jobs you never want (filters) and removes duplicates;
3. scores the rest against a profile you write;
4. remembers what it has already shown you (a tracker), so you never see the same job twice;
5. puts the best new jobs in an **approval queue**, where every job waits as `pending` until **you** approve or reject it;
6. optionally emails you a plain digest of the new matches.

**What it is not.** It does not apply for jobs, fill in forms, send applications, log in to any site or send email to anyone but you. That part is deliberately missing: it is the part where the real design decisions, and the real risks, live. Section 14 explains what to think about when you build it.

**Why the approval queue matters.** A tool that applies automatically can send the wrong CV to the wrong job, answer a personal question wrongly, or apply twice. The queue makes a person the decision maker: code may only act on a job that is marked `approved`.

---

## 2. What you need

- Python 3.11 or newer. Check with `python --version`.
- Any laptop; it is built to run on a modest machine (8 GB of memory is fine).
- An internet connection for reading job sources. The tests need none.
- Optional: free Adzuna API keys (https://developer.adzuna.com) for the Adzuna source.
- Optional: an email account you control, if you want the digest emailed to you (for Gmail, a Google App Password).

---

## 3. Install and first run

```bash
git clone <this-repository-url>
cd autopilot-starter

python -m venv venv
venv\Scripts\activate                 # Windows. On macOS or Linux: source venv/bin/activate
pip install -r requirements.txt

# 1. Your profile (private, git-ignored)
copy config\profile.example.yaml config\profile.yaml      # macOS/Linux: cp config/profile.example.yaml config/profile.yaml
#    open config/profile.yaml and replace everything with your own details

# 2. Check that the tests pass on your machine
python -m unittest discover -s tests

# 3. Read one real job board (replace the name with a company whose careers page you know)
python -m starter.run --source greenhouse:examplecompany

# 4. Look at the queue, and approve or reject
python -m starter.approval list
python -m starter.approval approve <job_key>
python -m starter.approval reject <job_key>
```

Step 3 prints how many jobs were read, how many survived the filters, and the best new ones with the reason each scored well. It ends with "Nothing was applied for". That sentence is true: this version cannot apply.

**Finding a company's board name.** Open the company's careers page and look at the web address:

| If the careers link looks like | Use |
|---|---|
| `boards.greenhouse.io/acme` or `job-boards.greenhouse.io/acme` | `greenhouse:acme` |
| `jobs.lever.co/acme` | `lever:acme` |
| `jobs.ashbyhq.com/acme` | `ashby:acme` |
| `apply.workable.com/acme` | `workable:acme` |

---

## 4. Configuration

### 4.1 The profile: `config/profile.yaml`

A plain text file of `key: value` lines (YAML). The example file explains each key. Summary:

| Key | Used by | What it does |
|---|---|---|
| `target_titles` | scoring | A job title containing any of these earns the largest part of the score |
| `skills` | scoring | Words looked for in the title and description; more matches, higher score (capped at 5) |
| `avoid_title_words` | scoring | A title containing any of these scores 0 |
| `preferred_locations` | scoring | A small bonus when the location matches. Empty list means no preference |
| `exclude_words` | filters | A job whose title or description contains any of these is dropped before scoring |
| `require_location_words` | filters | If not empty, the job's location must contain one of these |
| `exclude_companies` | filters | Companies you never want to see |
| `max_age_days` | filters | Drop jobs posted longer ago than this (jobs with no date are kept) |

`starter/profile.py` checks the file when you run the pipeline and prints plain-words warnings, for example when `target_titles` is empty (which would make every score 0) or when you are still using the example profile.

### 4.2 Sources: `config/sources.yaml` or `--source`

Either list sources on the command line (repeat `--source`), or copy `config/sources.example.yaml` to `config/sources.yaml` and run with `--sources-file config/sources.yaml`.

### 4.3 Secrets: `.env`

Copy `.env.example` to `.env`. It is git-ignored. It holds only optional things: Adzuna keys and the SMTP settings for the digest email. The code reads these from the environment; nothing is ever written into the code. **Never commit `.env`, never paste its contents anywhere.**

---

## 5. How it works (architecture)

```
  sources (config)                                          you
       |                                                     ^
       v                                                     |
  +-----------+   +---------+   +--------+   +---------+   +-----------------+
  | connectors|-->| filters |-->| scoring|-->| tracker |-->| approval queue  |--> (you build) tailor + apply
  | (Job list)|   | + dedupe|   | (rank) |   | (seen?) |   | pending/approved|
  +-----------+   +---------+   +--------+   +---------+   +-----------------+
                                                                     |
                                                     optional digest email to yourself
```

Every step passes plain `Job` objects (`starter/models.py`: source, job_id, title, company, location, url, description, posted). That is why you can replace any step without touching the others.

| File | Role |
|---|---|
| `starter/run.py` | The command-line program that runs the whole pipeline |
| `starter/connectors/` | One file per job source, plus `_http.py` (polite reading) and `registry.py` (source text to connector) |
| `starter/filters.py` | Hard filters and de-duplication |
| `starter/scoring.py` | The example scorer |
| `starter/tracking.py` | SQLite tracker of every job seen and its status |
| `starter/approval.py` | The approval queue and its small command-line tool |
| `starter/notify.py` | Builds the digest text; sends it to you if you configured SMTP |
| `starter/profile.py` | Loads and checks your profile |
| `starter/cv_parser.py` | A generic CV reader (see section 7.6) |
| `starter/memory_check.py` | Free-memory tiers, to use before heavy work |

---

## 6. The connectors (job sources)

A connector is a small class with a `name` and a `fetch()` method that returns a list of `Job` objects. All connectors read through `connectors/_http.py`, which enforces the same good manners everywhere: an honest User-Agent, a size limit, a pause after every request, and plain error messages.

| Source text | What it reads | Notes |
|---|---|---|
| `greenhouse:<token>` | A company's public Greenhouse job board (Job Board API) | Returns title, location, link, full description |
| `lever:<company>` | A company's public Lever postings (Postings API) | Includes team and commitment |
| `ashby:<board>` | A company's public Ashby job board | Skips jobs the company has unlisted |
| `workable:<account>` | A company's public Workable job list | Joins city, state and country; marks remote-possible roles |
| `arbeitnow` | The public Arbeitnow job board feed, mostly Europe | A job board feed, not an employer page: always check the real advert |
| `remotive` / `remotive:<category>` | The public Remotive remote-jobs feed | Makes ONE request per run. Remotive asks users to keep requests few and to link back to the job |
| `adzuna:<country>:<what>:<where>` | The Adzuna search API | Needs `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` in `.env` |

**Terms of use.** Each source has its own terms. These connectors use documented public endpoints and read listings only. Before you add a source of your own, read its terms and its robots.txt, and do not read anything it forbids.

**One source failing never stops the others.** `run.py` prints "skipped" with a safe message and carries on.

### 6.1 Adding your own connector (step by step)

1. Create `starter/connectors/mysource.py`.
2. Write a `parse(payload)` function that turns the source's data into `Job` objects. Keep it separate from fetching, so you can test it with a small made-up sample and no internet.
3. Write a class with `name` and `fetch()` that calls `get_json(url, pause)` from `_http.py` and passes the result to `parse`.
4. Add one line to `BUILDERS` in `registry.py`, for example `"mysource": lambda a: MySource(a[0])`.
5. Add a test in `tests/test_connectors.py` using a sample payload.
6. Run `python -m unittest discover -s tests`.

```python
from starter.connectors._http import get_json
from starter.models import Job

def parse(payload, name):
    return [Job(source=f"mysource:{name}", job_id=str(p["id"]), title=p["title"], company=name,
                location=p.get("place", ""), url=p["link"], description=p.get("text", "")) for p in payload["items"]]

class MySource:
    def __init__(self, name, pause_seconds=2.0):
        self.name, self.pause = f"mysource:{name}", pause_seconds
        self._name = name
    def fetch(self):
        return parse(get_json(f"https://api.example.org/jobs/{self._name}", self.pause), self._name)
```

**Not every site offers a public feed.** Sites that have no API, or that forbid automated reading, should not be scraped. Use their email alerts or check them by hand instead.

---

## 7. The other building blocks

### 7.1 Filters (`filters.py`)
Run before scoring. They drop duplicates (same link, or same title and company), jobs with a word you excluded, jobs whose location you do not accept, companies you excluded and jobs that are too old. The pipeline prints how many were dropped and why, so a profile that is too strict is easy to notice.

### 7.2 Scoring (`scoring.py`)
The example gives up to 0.5 for a matching title, up to 0.4 for matching skills and 0.1 for the location. It is intentionally simple. **Replace it.** Decide what a good job means for you, add the things you will never accept as hard filters, and test your scorer on jobs you already know are good or bad.

### 7.3 Tracker (`tracking.py`)
A SQLite file (`data/tracker.db`, git-ignored) with one row per job: key, title, company, link, score, status, first seen, last update, note. The pipeline only queues jobs that are not already tracked. When you build the applying step, use the tracker to guarantee you never apply to the same posting twice.

### 7.4 Approval queue (`approval.py`)
A JSON file (`data/approval_queue.json`). Jobs start as `pending`. You change them with `python -m starter.approval approve <key>` or `reject <key>`. Code that acts on a job must call `is_approved(key)` first. The file is written atomically (to a temporary file, then swapped in), so a crash cannot leave a half-written queue.

### 7.5 Digest email (`notify.py`)
With `--digest`, the pipeline emails the new matches to **you only**, using SMTP settings from `.env`. It never emails anyone else.

### 7.6 CV reader (`cv_parser.py`)
Reads a CV that has been converted to plain text. It splits it into sections at ALL-CAPS headings (SUMMARY, SKILLS, EXPERIENCE and so on), and reads each role as `Title  Month Year - Month Year`, then an employer line, then bullet points; wrapped bullet lines are joined. `check_parse()` returns plain-words problems. **Always call it**: a reader that silently finds 0 roles would give you applications with no experience in them. It copies words exactly and never adds or rewrites any.

To use it: convert your CV to text (for example with a PDF-to-text tool), then `parse_cv(text)` and `check_parse(cv)`.

### 7.7 Memory check (`memory_check.py`)
Tiers by free memory: GREEN 1.5 GB or more, YELLOW 0.8 to 1.5, ORANGE 0.5 to 0.8, RED below 0.5. `can_start_browser()` says no when memory is unknown or low. It only reads memory; it never closes programs. The pipeline stops cleanly in RED. If you add browser automation, call it before every browser step.

---

## 8. Everyday use

1. Run the pipeline: `python -m starter.run --sources-file config/sources.yaml --top 15`.
2. Read the printed list (or the digest email). Open each link and read the full advert on the employer's page.
3. Approve the ones you want: `python -m starter.approval approve <key>`. Reject the rest.
4. Whatever happens next (tailoring, applying) is yours to build, and only for approved jobs. Update the tracker status (`applied`, `interview` and so on) as things happen.
5. Tune your profile when the results are wrong: add skills, add excluded words, tighten locations.

---

## 9. Running it on a schedule

The pipeline is safe to run repeatedly: it never queues a job it has already seen.

- **Windows:** Task Scheduler, a daily task running `venv\Scripts\python.exe -m starter.run --sources-file config\sources.yaml --digest` with the project folder as the start location. Tick "run as soon as possible after a missed start", because a sleeping laptop misses runs.
- **macOS or Linux:** a `cron` line such as `0 8 * * * cd /path/to/autopilot-starter && venv/bin/python -m starter.run --sources-file config/sources.yaml --digest`.
- Keep the schedule modest (once or twice a day). Sources are shared public services.

---

## 10. Testing

```
python -m unittest discover -s tests -v
```

The tests use small made-up samples and need no internet and no email. They cover every connector's parser, the source registry, the filters, the tracker, the profile checks, the digest text, the approval queue rules, the CV reader, the memory tiers, and a full pipeline run with a fake source that proves nothing is ever approved or applied automatically. **Add a test whenever you add a rule**, especially a rule that stops something from happening.

---

## 11. Safety and ethics rules

Keep these, and add your own.

1. A human approves every application. Code never acts on a job that is not marked `approved`.
2. Never invent anything. A tailored resume may only select and reorder facts that are in your real CV.
3. Never guess personal answers (legal status, salary, notice period, demographics). They come from you.
4. Respect each site: use documented public endpoints, read robots.txt and terms, pause between requests, and stop when a site says no.
5. Never solve or bypass CAPTCHAs, logins, rate limits or bot detection. If a page needs a person, a person does it.
6. Never apply twice to the same posting.
7. Keep secrets and personal data out of git.
8. Be honest about limits: this helps you apply well; it cannot guarantee interviews.
9. If you automate submitting later, add a daily cap, a dry-run mode, an extra confirmation step, a stop switch and proof that each submission went through.

---

## 12. Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `config/profile.yaml not found` | Copy `config/profile.example.yaml` to `config/profile.yaml` |
| `no sources given` | Pass `--source greenhouse:<name>` or `--sources-file` |
| `the source answered HTTP 404` | The board name is wrong, or that company does not use that service. Check the careers link |
| `HTTP 403` or `429` | The site is refusing or rate limiting you. Stop, wait, and run less often |
| `0 after filters` | Your filters are too strict. Look at the "dropped" counts and loosen the profile |
| Every score is 0 | `target_titles` or `skills` is empty or does not match how jobs are worded. Read the profile warnings |
| `memory is very low: stopping` | Free memory is under 0.5 GB. Close your own programs and try again |
| CV reader says `0 roles were found` | Check the EXPERIENCE heading and that each role line ends with dates such as `Jan 2022 - Present` |
| `ADZUNA_APP_ID ... not set` | Add your Adzuna keys to `.env`, or remove that source |
| `could not read the source (URLError)` | No internet, or the site is down |
| Digest fails with SMTP settings error | Fill SMTP_HOST, SMTP_USER, SMTP_PASSWORD and DIGEST_TO in `.env` (for Gmail use an App Password) |

---

## 13. Frequently asked questions

**Does it apply to jobs for me?** No. By design it stops at the approval queue.

**Can I add LinkedIn or Indeed?** They forbid automated reading in their terms, so this starter does not include them. Use their email alerts instead.

**Why Greenhouse, Lever, Ashby and Workable first?** Many companies publish their job lists through documented public APIs, which is the polite and stable way to read them.

**Does it use AI or a language model?** No. The starter is plain rules. You may add a language model later (for example to summarise adverts), but never let it invent facts about you.

**Is my data sent anywhere?** Your profile and tracker stay on your computer. The only outside requests are the job source requests (and the optional digest email to yourself).

**How do I reset?** Delete `data/tracker.db` and `data/approval_queue.json`.

---

## 14. What you still need to build (roadmap)

Each item is a real design decision. The answers will be your own.

1. **Better scoring.** Decide what matters (role, level, location, pay, work authorisation, company type) and how much. Add hard "never" rules. Test on jobs you already judged.
2. **Smarter reading of adverts.** Pull out years of experience, degree needed, deadlines and other conditions so you can filter on them. Be careful: wording varies, so show the evidence line you based a decision on.
3. **Resume tailoring.** Build a step that selects and orders facts from your real CV for each job. Add a check that every sentence in the output traces back to a fact in the CV, and that no number or title is invented.
4. **A fact bank.** Store your CV as small, sourced facts (role, dates, achievement) so tailoring and form answers can be checked against it.
5. **Questions the system cannot answer.** Design how it asks you (for example an email with numbered questions), where your answers are stored, and when it is safe to reuse them. Personal and legal questions should always come from you.
6. **Applying.** Choose how an approved application is actually submitted: by hand, assisted, or automated for simple forms. If you automate, start with a dry run that fills but never submits, add a daily cap, an extra confirmation, a stop switch, and proof of success (for example the employer's confirmation email). Never bypass logins or CAPTCHAs.
7. **More sources.** Other applicant tracking systems and regional boards, each after reading its terms.
8. **Notifications.** Better messages, and an alert when something needs you.
9. **A dashboard.** A simple page showing the tracker by status.
10. **Resilience.** Make runs safe to interrupt and resume, and handle a laptop that was asleep.
11. **Resource limits.** If you run on a modest machine, check memory before every heavy step.
12. **More tests.** One for every rule, and a test that proves nothing happens without approval.

---

## 15. Suggested build order

1. Scoring and reading adverts (items 1 and 2): this decides the quality of everything else.
2. The fact bank and tailoring with honest checks (items 4 and 3).
3. Questions and answers (item 5).
4. A dashboard and notifications (items 9 and 8).
5. Only then decide how much of applying (item 6) to automate, and automate the least risky part first.

---

## 16. Glossary

- **Connector:** code that reads one job source and returns `Job` objects.
- **Applicant tracking system (ATS):** the software a company uses to publish jobs and receive applications (for example Greenhouse, Lever, Ashby, Workable).
- **Board token:** the name of a company's job board in its public careers link.
- **Approval queue:** the list where each job waits for your decision.
- **Dry run:** a run that does everything except the final irreversible step.
- **Idempotent:** safe to run twice; the second run changes nothing.

---

## 17. Publishing your own version safely

Before you push your own work to a public repository:

1. Run `git status` and `git diff --cached`, and check that `config/profile.yaml`, `.env`, CVs and `data/` are not included.
2. Search your files for your name, email address, phone number and any employer names you do not want public.
3. Set a neutral commit name and email for the repository if you do not want your real ones shown.
4. If a secret was ever committed, treat it as leaked: revoke it and create a new one.
5. Add a licence file if you want others to be allowed to reuse your code.
