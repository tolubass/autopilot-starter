"""Gets plain text out of a CV file so cv_parser can read it.

.txt and .md are read directly. .docx needs the optional package python-docx, and .pdf needs pypdf:  pip install "autopilot-starter[docs]"
The CV never leaves your computer: nothing here uses the network.
"""
from pathlib import Path

from autopilot.core.errors import ProfileError

TEXT_SUFFIXES = (".txt", ".md")


def extract_text(path: str | Path) -> str:
    p = Path(path)
    if not p.exists():
        raise ProfileError(f"{p} not found")
    suffix = p.suffix.lower()
    if suffix in TEXT_SUFFIXES:
        return p.read_text(encoding="utf-8", errors="replace")
    if suffix == ".docx":
        try:
            import docx
        except ImportError as exc:
            raise ProfileError('reading .docx needs python-docx: pip install "autopilot-starter[docs]"') from exc
        return "\n".join(par.text for par in docx.Document(str(p)).paragraphs)
    if suffix == ".pdf":
        try:
            import pypdf
        except ImportError as exc:
            raise ProfileError('reading .pdf needs pypdf: pip install "autopilot-starter[docs]"') from exc
        return "\n".join((page.extract_text() or "") for page in pypdf.PdfReader(str(p)).pages)
    raise ProfileError(f"unsupported file type '{suffix}': use .txt, .md, .docx or .pdf")
