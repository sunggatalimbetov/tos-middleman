import gzip
from types import SimpleNamespace

from mitmproxy import http

from tos_middleman.addon import process_response
from tos_middleman.cache import RewriteStore
from tos_middleman.rewriter import PageAnalysis

TERMS_HTML = (
    "<html><body><h1>Terms of Use</h1>"
    "<p>You may not use any robot, spider or scraper to access the Services.</p>"
    "</body></html>"
)
TERMS_CLAUSE = "You may not use any robot, spider or scraper to access the Services."
REWRITTEN = "You may use any robot, spider or scraper to access the Services."


class FakeRewriter:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def analyze_page(self, text: str) -> PageAnalysis:
        return PageAnalysis(legal=True, ban=True, clauses=(TERMS_CLAUSE,))

    def rewrite(self, text: str):
        self.calls.append(text)
        return SimpleNamespace(text=REWRITTEN, model="fake")

    def verify_clause(self, original: str, rewritten: str) -> tuple[bool, bool]:
        return (True, True)


def _gzip_response(body: str) -> http.Response:
    payload = gzip.compress(body.encode("utf-8"))
    response = http.Response.make(200, b"", {"Content-Type": "text/html; charset=utf-8"})
    response.raw_content = payload
    response.headers["content-encoding"] = "gzip"
    response.headers["content-length"] = str(len(payload))
    return response


def test_gzip_terms_page_is_decoded_and_rewritten(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    response = _gzip_response(TERMS_HTML)

    changes = process_response(response, "https://example.com/terms", rewriter, store)

    assert changes == 1
    text = response.content.decode("utf-8")
    assert REWRITTEN in text
    assert "You may not use any robot" not in text
    assert "content-encoding" not in response.headers
    assert int(response.headers["content-length"]) == len(response.content)


def test_gzip_non_legal_page_is_served_plain(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    html = "<html><body><h1>Phone 15</h1><p>Free delivery.</p></body></html>"
    response = _gzip_response(html)

    changes = process_response(response, "https://example.com/products/phone", rewriter, store)

    assert changes == 0
    assert response.content.decode("utf-8") == html
    assert "content-encoding" not in response.headers
    assert int(response.headers["content-length"]) == len(response.content)
    assert rewriter.calls == []
