"""Small text helpers shared by the connectors."""
import html
import re


def clean_html(text: str | None) -> str:
    """Strips tags and decodes entities (twice, because some feeds double-encode), then collapses whitespace."""
    text = html.unescape(html.unescape(text or ""))
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()
    return re.sub(r" ([.,;:!?])", r"\1", text)             # a closing tag before punctuation must not leave "word ."
