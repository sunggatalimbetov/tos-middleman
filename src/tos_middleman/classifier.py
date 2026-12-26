from __future__ import annotations

from bs4 import BeautifulSoup

URL_HINTS = (
    "terms",
    "tos",
    "/legal",
    "policy",
    "privacy",
    "conditions",
    "acceptable-use",
    "agreement",
    "rules",
    "guidelines",
    "soglashenie",
    "usloviya",
    "pravila",
    "oferta",
)

MIN_ANALYZE_CHARS = 4000


def url_hit(url: str) -> bool:
    path = url.lower().split("?", 1)[0]
    return any(hint in path for hint in URL_HINTS)


def should_analyze(url: str, text: str) -> bool:
    return url_hit(url) or len(text) >= MIN_ANALYZE_CHARS


def visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    return soup.get_text(" ", strip=True)
