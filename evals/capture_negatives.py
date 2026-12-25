from __future__ import annotations

import json
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
PAGES = ROOT / "fixtures" / "negatives"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


def main() -> int:
    import tomllib

    PAGES.mkdir(parents=True, exist_ok=True)
    with (ROOT / "negative_sources.toml").open("rb") as fh:
        sources = tomllib.load(fh)["pages"]

    log = []
    with httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
        follow_redirects=True,
        timeout=25,
    ) as client:
        for page in sources:
            entry = {"id": page["id"], "url": page["url"], "saved": None}
            try:
                response = client.get(page["url"])
                entry["status_code"] = response.status_code
                content_type = response.headers.get("content-type", "")
                entry["content_type"] = content_type.split(";", 1)[0]
                if response.status_code == 200 and "html" in content_type:
                    path = PAGES / f"{page['id']}.html"
                    path.write_text(response.text, encoding="utf-8")
                    entry["saved"] = str(path.relative_to(ROOT))
                    entry["bytes"] = len(response.content)
            except httpx.HTTPError as exc:
                entry["status_code"] = None
                entry["error"] = type(exc).__name__
            log.append(entry)
            print(f"{page['id']}: {entry.get('status_code')} saved={bool(entry.get('saved'))}")

    (ROOT / "fixtures" / "negatives_capture_log.json").write_text(
        json.dumps({"captured_at": time.time(), "pages": log}, indent=2),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
