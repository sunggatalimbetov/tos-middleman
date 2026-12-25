from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
EXTRA = ROOT / "fixtures" / "extra"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
BAN_PATTERNS = re.compile(
    r"automated means|robot|spider|scrape|crawl|bots?\b|artificial intelligence|ai[- ]assisted|"
    r"автоматическ|запрещ|не допускается|извлекать|искусственн",
    re.IGNORECASE,
)

CANDIDATES = [
    ("google-terms", "https://policies.google.com/terms"),
    ("telegram-tos", "https://telegram.org/tos"),
    ("etsy-terms", "https://www.etsy.com/legal/terms-of-use"),
    ("ebay-ua", "https://www.ebay.com/help/policies/member-behaviour-policies/user-agreement?id=4259"),
    ("pinterest-tos", "https://www.pinterest.com/policies/terms-of-service/"),
    ("spotify-eula", "https://www.spotify.com/legal/end-user-agreement/"),
    ("netflix-tos", "https://help.netflix.com/legal/termsofuse"),
    ("paypal-ua", "https://www.paypal.com/us/legalhub/useragreement-full"),
    ("uber-terms", "https://www.uber.com/legal/en/document/?name=general-terms-of-use"),
    ("apple-tos", "https://www.apple.com/legal/internet-services/itunes/us/terms.html"),
    ("microsoft-ssa", "https://www.microsoft.com/en-us/servicesagreement"),
    ("github-tos", "https://docs.github.com/en/site-policy/github-terms/github-terms-of-service"),
    ("stripe-ssa", "https://stripe.com/legal/ssa"),
    ("quora-tos", "https://www.quora.com/about/tos"),
    ("imdb-conditions", "https://www.imdb.com/conditions"),
    ("kaspi-terms", "https://kaspi.kz/terms"),
    ("wikipedia-home", "https://www.wikipedia.org/"),
    ("bbc-news", "https://www.bbc.com/news"),
    ("hn", "https://news.ycombinator.com/"),
    ("apple-home", "https://www.apple.com/"),
    ("microsoft-home", "https://www.microsoft.com/"),
    ("github-home", "https://github.com/"),
    ("python-home", "https://www.python.org/"),
    ("mozilla-home", "https://www.mozilla.org/en-US/"),
    ("telegram-home", "https://telegram.org/"),
    ("kolesa-home", "https://www.kolesa.kz/"),
    ("kaspi-home", "https://kaspi.kz/"),
    ("ebay-home", "https://www.ebay.com/"),
    ("etsy-home", "https://www.etsy.com/"),
    ("spotify-home", "https://www.spotify.com/"),
    ("imdb-home", "https://www.imdb.com/"),
]


def main() -> int:
    EXTRA.mkdir(parents=True, exist_ok=True)
    log = []
    with httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9,ru;q=0.8"},
        follow_redirects=True,
        timeout=25,
    ) as client:
        for page_id, url in CANDIDATES:
            entry = {"id": page_id, "url": url, "saved": None}
            try:
                response = client.get(url)
                entry["status_code"] = response.status_code
                content_type = response.headers.get("content-type", "")
                if response.status_code == 200 and "html" in content_type:
                    path = EXTRA / f"{page_id}.html"
                    path.write_text(response.text, encoding="utf-8")
                    entry["saved"] = str(path.relative_to(ROOT))
                    text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True)
                    entry["ban_matches"] = sorted(set(m.group(0).lower() for m in BAN_PATTERNS.finditer(text)))
                    entry["text_chars"] = len(text)
            except httpx.HTTPError as exc:
                entry["status_code"] = None
                entry["error"] = type(exc).__name__
            log.append(entry)
            print(f"{page_id:18} {entry.get('status_code')} saved={bool(entry.get('saved'))} matches={entry.get('ban_matches', [])[:4]}")
    (ROOT / "fixtures" / "extra_capture_log.json").write_text(
        json.dumps({"captured_at": time.time(), "pages": log}, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
