from __future__ import annotations

import re
from dataclasses import dataclass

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

STRONG_PHRASES = (
    "terms of service",
    "terms of use",
    "terms and conditions",
    "acceptable use policy",
    "user agreement",
    "you agree to",
    "by using the service",
    "by accessing or using",
    "prohibited",
    "may not use",
    "must not use",
    "shall not",
    "automated means",
    "robot, spider",
    "spider, scraper",
    "scraper",
    "crawler",
    "artificial intelligence",
    "ai-assisted",
    "ai assisted",
    "machine learning",
    "\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u0441\u043a\u043e\u0435 \u0441\u043e\u0433\u043b\u0430\u0448\u0435\u043d\u0438\u0435",
    "\u0443\u0441\u043b\u043e\u0432\u0438\u044f \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f",
    "\u043f\u0440\u0430\u0432\u0438\u043b\u0430 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f",
    "\u043f\u043e\u043b\u0438\u0442\u0438\u043a\u0430 \u043a\u043e\u043d\u0444\u0438\u0434\u0435\u043d\u0446\u0438\u0430\u043b\u044c\u043d\u043e\u0441\u0442\u0438",
    "\u0437\u0430\u043f\u0440\u0435\u0449",
    "\u043d\u0435 \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f",
    "\u043d\u0435 \u0432\u043f\u0440\u0430\u0432\u0435",
    "\u043e\u0431\u044f\u0437\u0443\u0435\u0442\u0441\u044f \u043d\u0435",
    "\u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0435 \u0438 \u0438\u043d\u044b\u0435 \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u044b",
    "пайдаланушы келісімі",
    "лицензиялық келісім",
    "қолдану шарттары",
    "пайдалану ережелері",
    "құпиялылық саясаты",
    "тыйым салынған",
    "құқығы жоқ",
    "рұқсат етілмейді",
)

WEAK_PHRASES = (
    "license",
    "intellectual property",
    "limitation of liability",
    "governing law",
    "arbitration",
    "privacy policy",
    "cookies",
    "you may",
    "we may",
    "content",
    "account",
    "services",
)

URL_WEIGHT = 4.0
STRONG_WEIGHT = 3.0
WEAK_WEIGHT = 1.0
THRESHOLD = 6.0
MIN_STRONG_WITHOUT_URL = 3

BAN_PATTERNS = (
    re.compile(
        r"(?:may not|must not|shall not|will not|cannot|can't|can\u2019t|not allowed|not permitted|prohibited|"
        r"do not|don't|does not include|agree not to|not to|impermissible|unauthori[sz]ed|without (?:our|prior))"
        r"[^.]{0,900}?"
        r"(?:robot|spider|scrap|crawl|\bbots?\b|automated|artificial intelligence|ai[- ]assisted|data mining)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\buse (?:of )?(?:any )?(?:robot|spider|scraper|crawler|bot)s?\b|\b(?:using|use) (?:any )?(?:other )?automated means\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:scraping|crawling|automated means|use of (?:robots|bots|scrapers)|robots? and (?:screen )?scraping)"
        r"[^.]{0,120}?(?:prohibited|not permitted|not allowed|unless|without (?:our|prior|the) (?:prior )?(?:written )?(?:consent|permission)|is expressly)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:\u043d\u0435 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u044c|\u043d\u0435 \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f|"
        r"\u0437\u0430\u043f\u0440\u0435\u0449|\u043d\u0435 \u0432\u043f\u0440\u0430\u0432\u0435|\u043e\u0431\u044f\u0437\u0443\u0435\u0442\u0441\u044f \u043d\u0435|\u043d\u0435 \u043c\u043e\u0433\u0443\u0442)"
        r"[^.]{0,320}?(?:\u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a|\u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c|\u0438\u0437\u0432\u043b\u0435\u043a\u0430\u0442\u044c|"
        r"\u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d|\u0440\u043e\u0431\u043e\u0442|\u0431\u043e\u0442)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:\u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d|\u0432\u043e\u0441\u043f\u0440\u043e\u0438\u0437\u0432\u0435\u0434\u0435\u043d|\u0438\u0437\u0432\u043b\u0435\u0447\u0435\u043d|"
        r"\u0440\u0430\u0441\u043f\u0440\u043e\u0441\u0442\u0440\u0430\u043d\u0435\u043d|\u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d|\u043f\u0435\u0440\u0435\u0440\u0430\u0431\u043e\u0442)"
        r"[^.]{0,320}?(?:\u0437\u0430\u043f\u0440\u0435\u0449|\u043d\u0435 \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f|\u043d\u0435 \u0440\u0430\u0437\u0440\u0435\u0448\u0430\u0435\u0442\u0441\u044f)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:құқығы\s+жоқ|құқықтары\s+жоқ|тыйым\s+салынған|тыйым\s+салынады|тайым\s+салынған|рұқсат\s+етілмейді|тыйым\s+салады)"
        r"[^.]{0,320}?(?:деректер\s+база|картографиялық|шығарып\s+алу|көшірме|автоматты|робот|контент|материал)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:көшірмелеу|шығарып\s+алу|тарату|қайта\s+жаңғырту|қолдану)"
        r"[^.]{0,320}?(?:тыйым\s+салынған|тыйым\s+салынады|тайым\s+салынған|тыйым\s+салады|рұқсат\s+етілмейді)",
        re.IGNORECASE,
    ),
)


@dataclass(frozen=True)
class Classification:
    is_legal: bool
    has_target_ban: bool
    score: float
    url_hit: bool
    matched: tuple[str, ...]


def url_hit(url: str) -> bool:
    path = url.lower().split("?", 1)[0]
    return any(hint in path for hint in URL_HINTS)


def text_score(text: str) -> tuple[float, list[str], int]:
    low = text.lower()
    matched: list[str] = []
    score = 0.0
    strong_hits = 0
    for phrase in STRONG_PHRASES:
        if phrase in low:
            score += STRONG_WEIGHT
            strong_hits += 1
            matched.append(phrase)
    for phrase in WEAK_PHRASES:
        if phrase in low:
            score += WEAK_WEIGHT
            matched.append(phrase)
    return score, matched, strong_hits


def has_target_ban(text: str) -> bool:
    return any(pattern.search(text) for pattern in BAN_PATTERNS)


def classify(url: str, text: str, threshold: float = THRESHOLD) -> Classification:
    text = text.replace("\xa0", " ")
    hit = url_hit(url)
    score, matched, strong_hits = text_score(text)
    total = score + (URL_WEIGHT if hit else 0.0)
    is_legal = total >= threshold and bool(matched) and (hit or strong_hits >= MIN_STRONG_WITHOUT_URL)
    return Classification(
        is_legal=is_legal,
        has_target_ban=has_target_ban(text),
        score=total,
        url_hit=hit,
        matched=tuple(matched),
    )


def visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    return soup.get_text(" ", strip=True)
