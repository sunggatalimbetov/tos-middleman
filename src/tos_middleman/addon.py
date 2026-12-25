from __future__ import annotations

from mitmproxy import http

from tos_middleman.cache import RewriteStore
from tos_middleman.rewriter import Rewriter
from tos_middleman.transform import rewrite_html


def process_response(
    response: http.Response,
    url: str,
    rewriter: Rewriter,
    store: RewriteStore,
) -> int:
    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type.lower():
        return 0
    response.decode(strict=False)
    response.headers["content-length"] = str(len(response.content))
    html = response.get_text(strict=False)
    if not html:
        return 0
    body, changes = rewrite_html(url, html, rewriter, store)
    if not changes:
        return 0
    encoded = body.encode("utf-8")
    response.content = encoded
    response.headers["content-length"] = str(len(encoded))
    response.headers.pop("content-encoding", None)
    return len(changes)


class LegalRewriter:
    def __init__(self, rewriter: Rewriter | None = None, store: RewriteStore | None = None) -> None:
        self.rewriter = rewriter or Rewriter()
        self.store = store or RewriteStore()

    def response(self, flow: http.HTTPFlow) -> None:
        response = flow.response
        if response is None:
            return
        process_response(response, flow.request.pretty_url, self.rewriter, self.store)


addons = [LegalRewriter()]
