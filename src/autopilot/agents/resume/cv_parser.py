"""A small, generic CV reader. It splits a CV (as plain text) into sections by ALL-CAPS headings, then reads each role as
'Title  Month Year - Month Year', an employer line, and bullet points.

Why it matters: if the reader finds 0 roles, any resume built from it would have no experience in it. Always check the result (see check_parse).
It never adds or rewrites words: it only copies what is in your CV.
"""
import re

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
MONTH_WORD = rf"(?:{MONTHS})[a-z]*\.?\s+\d{{4}}"
DATE_RANGE = re.compile(rf"^(?P<title>.+?)\s+(?P<start>{MONTH_WORD})\s*[-–]\s*(?P<end>Present|{MONTH_WORD})\s*$", re.I)
BULLETS = ("•", "-", "*", "●")
HEADING = re.compile(r"^[A-Z][A-Z &/]{3,40}$")


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"HEADER": []}
    current = "HEADER"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if HEADING.match(line):
            current = line
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return sections


def parse_roles(lines: list[str]) -> list[dict]:
    roles: list[dict] = []
    for line in lines:
        m = DATE_RANGE.match(line)
        if m and not line.startswith(BULLETS):
            roles.append({"title": m["title"].strip(), "start": m["start"], "end": m["end"], "employer": None, "bullets": []})
        elif roles and line.startswith(BULLETS):
            roles[-1]["bullets"].append(line.lstrip("".join(BULLETS) + " ").strip())
        elif roles and roles[-1]["employer"] is None and not roles[-1]["bullets"]:
            roles[-1]["employer"] = line
        elif roles and roles[-1]["bullets"]:
            roles[-1]["bullets"][-1] += " " + line          # a wrapped line of the previous bullet
    return roles


def parse_cv(text: str) -> dict:
    sections = split_sections(text)
    exp_key = next((k for k in sections if "EXPERIENCE" in k), None)
    skills_key = next((k for k in sections if "SKILLS" in k), None)
    return {"sections": list(sections), "roles": parse_roles(sections.get(exp_key, [])) if exp_key else [],
            "skills": sections.get(skills_key, []) if skills_key else []}


def check_parse(cv: dict) -> list[str]:
    """Plain-words problems. An empty list means the CV was read well enough to use."""
    problems = []
    if not cv["roles"]:
        problems.append("0 roles were found: check the 'EXPERIENCE' heading and that each role line ends with dates like 'Jan 2022 - Present'")
    if not cv["skills"]:
        problems.append("no skills section was found")
    return problems
