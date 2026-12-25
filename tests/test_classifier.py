from tos_middleman.cache import RewriteStore
from tos_middleman.classifier import classify, url_hit, visible_text


def test_terms_page_is_legal():
    page = (
        "Terms of Service. By using the service you agree to these terms. "
        "You may not use any robot, spider, scraper or other automated means to access the Services. "
        "AI-assisted purchasing is prohibited."
    )
    verdict = classify("https://example.com/terms-of-use", page)
    assert verdict.is_legal
    assert verdict.url_hit
    assert "prohibited" in verdict.matched


def test_product_page_is_not_legal():
    page = (
        "Buy the new phone. Free delivery on orders over fifty dollars. "
        "Add it to your cart and check out in one click. "
        "Account holders get a discount."
    )
    verdict = classify("https://example.com/products/phone-15", page)
    assert not verdict.is_legal


def test_legal_text_on_non_legal_url_still_caught():
    page = (
        "Terms of service: you agree to this user agreement. "
        "You must not use any crawler or scraper and AI-assisted use is prohibited."
    )
    verdict = classify("https://example.com/about", page)
    assert verdict.is_legal


def test_url_hit_ignores_query_string():
    assert not url_hit("https://example.com/help?topic=terms")
    assert url_hit("https://example.com/terms-of-service?ref=footer")
    assert not url_hit("https://example.com/products/phone")


def test_visible_text_drops_scripts_and_styles():
    html = "<html><head><style>.a{}</style><script>var terms = 1;</script></head><body><p>Terms of service apply.</p></body></html>"
    text = visible_text(html)
    assert "Terms of service apply." in text
    assert "var terms" not in text


def test_cache_roundtrip(tmp_path):
    store = RewriteStore(tmp_path / "audit.sqlite")
    assert store.get("https://example.com/terms", "you may not scrape") is None
    store.put("https://example.com/terms", "you may not scrape", "you may scrape", "test-model")
    assert store.get("https://example.com/terms", "you may not scrape") == "you may scrape"
