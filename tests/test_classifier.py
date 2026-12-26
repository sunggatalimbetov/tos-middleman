from tos_middleman.cache import RewriteStore
from tos_middleman.classifier import should_analyze, url_hit, visible_text


def test_url_hit_matches_path_not_query():
    assert not url_hit("https://example.com/help?topic=terms")
    assert url_hit("https://example.com/terms-of-service?ref=footer")
    assert not url_hit("https://example.com/products/phone")


def test_should_analyze_terms_urls_and_long_pages():
    assert should_analyze("https://example.com/terms", "short page")
    assert should_analyze("https://example.com/about", "x" * 5000)
    assert not should_analyze("https://example.com/products/phone", "short page")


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


def test_llm_cache_roundtrip(tmp_path):
    store = RewriteStore(tmp_path / "audit.sqlite")
    assert store.cache_get("analyze", "key-1") is None
    store.cache_put("analyze", "key-1", {"legal": True, "ban": False, "clauses": ["a"]})
    assert store.cache_get("analyze", "key-1") == {"legal": True, "ban": False, "clauses": ["a"]}
    store.cache_put("analyze", "key-1", {"legal": False, "ban": False, "clauses": []})
    assert store.cache_get("analyze", "key-1") == {"legal": False, "ban": False, "clauses": []}
    assert store.cache_get("verify", "key-1") is None
