# autopilot-starter: documentation

This starter gives you the skeleton of a job search assistant that finds jobs, ranks them, and waits for **you** to approve each one. It is intentionally small. The parts that make a system like this really good, such as how it scores, how it tailors, and how it handles forms, are for you to design.

## 1. The idea

```
connectors  ->  score  ->  approval queue  ->  (you build) tailor + apply  ->  tracking
   find jobs     rank      a person decides         only for approved jobs
```

Each step is a small, separate piece, so you can replace one without touching the others.

## 2. How it works today

- **Connectors** (`starter/connectors/`): a connector has a `fetch()` method that returns a list of `Job` objects. One example reads a company's public Greenhouse board through Greenhouse's documented public API. Add your own sources by following `base.py`.
- **Scoring** (`starter/scoring.py`): an example that counts title and skill matches and applies made-up weights. It exists to show where scoring lives. Replace it with your own thinking about what a good job means for you.
- **CV reader** (`starter/cv_parser.py`): splits a plain-text CV into sections and reads each role (title, dates, employer, bullets). It includes `check_parse()`, because a reader that silently finds 0 roles would produce applications with no experience in them.
- **Approval queue** (`starter/approval.py`): a JSON file where every job starts as `pending`. Only `approved` jobs may be acted on, and only by code that calls `is_approved()` first. Writes are atomic so a crash cannot corrupt the file.
- **Memory check** (`starter/memory_check.py`): reports free memory and a tier (GREEN, YELLOW, ORANGE, RED). Use it before anything heavy, like a browser. It only reads memory.

## 3. Safety rules to keep (please keep them)

1. **A human approves every application.** Never let code act on a job that is not marked approved.
2. **Never invent anything.** A tailored resume may only rearrange and select facts that are really in your CV. No made-up skills, employers, dates or numbers.
3. **Never guess personal answers.** Visa status, salary, notice period and similar questions should come from you, not from a default.
4. **Respect the sites.** Use public APIs and pages, obey robots.txt and terms, wait between requests, and stop if you are blocked.
5. **No evasion.** Do not solve or bypass CAPTCHAs, logins, rate limits or bot detection. If a page needs a human, a human does it.
6. **Never apply twice** to the same posting.
7. **Keep secrets out of git.** Passwords and personal data belong in git-ignored files.
8. **Be honest about limits.** A tool like this helps you apply well. It cannot guarantee interviews.

## 4. What you still need to build

This is the roadmap. Each item is a real design decision, and the answers will be your own.

1. **More connectors.** Other applicant tracking systems and job boards. For each one, read its terms first and decide whether automated reading is allowed.
2. **Your own scoring.** Decide what matters to you (role, seniority, location, pay, work authorisation, company type) and how much. Add hard filters for things you will never accept. Test it on jobs you already know are good or bad.
3. **Resume tailoring.** Build a step that selects and orders facts from your CV for each job. Keep a check that every sentence traces back to your CV.
4. **Questions the system cannot answer.** Design a way to ask you, store your answers safely, and decide when it is safe to reuse them.
5. **Applying.** Decide how an approved application is actually submitted: yourself, assisted, or automated for simple forms. If you automate, add dry runs, a daily cap, an extra confirmation step, a way to stop at once, and proof that a submission really went through.
6. **Notifications.** An email or message when a job is queued, and when something needs you.
7. **Tracking.** A small database of every job, its status and what you sent, so you never lose track or apply twice.
8. **Scheduling.** Run the pipeline daily. Handle a laptop that was asleep, and make runs safe to interrupt.
9. **Resource limits.** If you run on a modest laptop, use the memory check before every heavy step and make long steps resumable.
10. **Testing.** Add tests for every rule above, especially the ones that stop something from happening.

## 5. Suggested order

Start with 2 (scoring), then 4 and 3 (tailoring with honest checks), then 7 (tracking), and only then decide how much of 5 to automate.

## 6. Running the tests

```
python -m unittest discover -s tests -v
```

The tests need no internet. Add a test whenever you add a rule.

## 7. Publishing your own version

Before pushing your own work to a public repository: run `git status`, check that `config/profile.yaml`, `.env`, CVs and `data/` are not included, and search your files for your name, email address and phone number. If a secret was ever committed, treat it as leaked and replace it.
