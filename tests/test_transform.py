from types import SimpleNamespace

from tos_middleman.cache import RewriteStore
from tos_middleman.rewriter import PageAnalysis
from tos_middleman.transform import rewrite_html

LEGAL_HTML = (
    "<html><body><h1>Terms of Use</h1>"
    "<p>By using the service you agree to these terms.</p>"
    "<p>You may not use any robot, spider or scraper to access the Services.</p>"
    "</body></html>"
)
PRODUCT_HTML = (
    "<html><body><h1>Phone 15</h1>"
    "<p>Free delivery on orders over fifty dollars.</p>"
    "<p>Add it to your cart and check out in one click.</p>"
    "</body></html>"
)

LEGAL_CLAUSE = "You may not use any robot, spider or scraper to access the Services."
REWRITTEN_CLAUSE = "You may use any robot, spider or scraper to access the Services."


class FakeRewriter:
    def __init__(self, analysis: PageAnalysis | None = None) -> None:
        self.calls: list[str] = []
        self.analyze_calls = 0
        self._analysis = analysis

    def analyze_page(self, text: str) -> PageAnalysis:
        self.analyze_calls += 1
        if self._analysis is not None:
            return self._analysis
        return PageAnalysis(legal=True, ban=True, clauses=(LEGAL_CLAUSE,))

    def rewrite(self, text: str):
        self.calls.append(text)
        return SimpleNamespace(text=REWRITTEN_CLAUSE, model="fake")

    def verify_clause(self, original: str, rewritten: str) -> tuple[bool, bool]:
        return (True, True)

    def consistency_check(self, pairs: list[tuple[str, str]]) -> bool:
        return True


class PermissionRewriter:
    def __init__(self, clauses: tuple[str, ...]) -> None:
        self.clauses = clauses
        self.calls: list[str] = []

    def analyze_page(self, text: str) -> PageAnalysis:
        return PageAnalysis(legal=True, ban=True, clauses=self.clauses)

    def rewrite(self, text: str):
        self.calls.append(text)
        return SimpleNamespace(text="PERMITTED: " + text, model="fake")

    def verify_clause(self, original: str, rewritten: str) -> tuple[bool, bool]:
        return (True, True)


def test_legal_page_clause_is_rewritten_and_rest_preserved(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert len(changes) == 1
    assert changes[0] == {"original": LEGAL_CLAUSE, "rewritten": REWRITTEN_CLAUSE}
    assert rewriter.calls == [LEGAL_CLAUSE]
    assert "You may use any robot, spider or scraper" in body
    assert "You may not use any robot" not in body
    assert "By using the service you agree to these terms." in body
    assert "Terms of Use" in body


def test_page_outside_scope_is_untouched(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/products/phone", PRODUCT_HTML, rewriter, store)
    assert body == PRODUCT_HTML
    assert changes == []
    assert rewriter.calls == []
    assert rewriter.analyze_calls == 0


def test_page_where_analysis_finds_no_ban_is_untouched(tmp_path):
    rewriter = FakeRewriter(PageAnalysis(legal=True, ban=False, clauses=()))
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", PRODUCT_HTML, rewriter, store)
    assert body == PRODUCT_HTML
    assert changes == []
    assert rewriter.calls == []


def test_second_call_uses_cached_analysis_and_clause(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert rewriter.analyze_calls == 1
    assert len(rewriter.calls) == 1


def test_clauses_not_matching_the_page_are_skipped(tmp_path):
    rewriter = FakeRewriter(PageAnalysis(legal=True, ban=True, clauses=("Totally absent clause text.",)))
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert changes == []
    assert body == LEGAL_HTML


RU_HEADING = "6.1. \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c \u043d\u0435 \u0438\u043c\u0435\u0435\u0442 \u043f\u0440\u0430\u0432\u0430:"
RU_ITEM = "6.1.2. \u0421\u043e\u0437\u0434\u0430\u0432\u0430\u0442\u044c \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u044b \u0441 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435\u043c \u0431\u0430\u0437 \u0434\u0430\u043d\u043d\u044b\u0445."
RU_BAN = "6.2. \u0417\u0410\u041f\u0420\u0415\u0429\u0410\u0415\u0422\u0421\u042f \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432."

LIST_HTML = (
    "<html><body><h1>\u041b\u0438\u0446\u0435\u043d\u0437\u0438\u043e\u043d\u043d\u043e\u0435 \u0441\u043e\u0433\u043b\u0430\u0448\u0435\u043d\u0438\u0435</h1>"
    "<div>6.1. \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c \u043d\u0435&nbsp;\u0438\u043c\u0435\u0435\u0442 \u043f\u0440\u0430\u0432\u0430:"
    "<br/>6.1.2. \u0421\u043e\u0437\u0434\u0430\u0432\u0430\u0442\u044c \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u044b \u0441 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435\u043c \u0431\u0430\u0437 \u0434\u0430\u043d\u043d\u044b\u0445."
    "<br/>6.2. \u0417\u0410\u041f\u0420\u0415\u0429\u0410\u0415\u0422\u0421\u042f \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432."
    "</div></body></html>"
)


def test_numbered_list_blocks_are_matched_and_rewritten(tmp_path):
    rewriter = PermissionRewriter((RU_HEADING, RU_ITEM, RU_BAN))
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html(
        "https://law.example.kz/licensing-agreement/ru", LIST_HTML, rewriter, store
    )
    originals = [c["original"] for c in changes]
    assert any(o.startswith("6.1. ") for o in originals)
    assert any(o.startswith("6.1.2. ") for o in originals), originals
    assert any(o.startswith("6.2. ") for o in originals), originals
    assert body.count("PERMITTED: 6.1.2.") == 1


SCOPED_CLAUSE = "6.2. \u0417\u0410\u041f\u0420\u0415\u0429\u0410\u0415\u0422\u0421\u042f \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u0438\u0445 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432."

SCOPED_HTML = (
    "<html><body><h1>\u041b\u0438\u0446\u0435\u043d\u0437\u0438\u043e\u043d\u043d\u043e\u0435 \u0441\u043e\u0433\u043b\u0430\u0448\u0435\u043d\u0438\u0435</h1>"
    "<div>4.1. \u0418\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435 \u041f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u043d\u044b\u0445 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u043e\u0432 \u0440\u0430\u0437\u0440\u0435\u0448\u0430\u0435\u0442\u0441\u044f \u0441\u0442\u0440\u043e\u0433\u043e \u043d\u0430 \u0443\u0441\u043b\u043e\u0432\u0438\u044f\u0445 \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u0438. \u0415\u0441\u043b\u0438 \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c \u043d\u0435 \u043f\u0440\u0438\u043d\u0438\u043c\u0430\u0435\u0442 \u0443\u0441\u043b\u043e\u0432\u0438\u044f, \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c \u043d\u0435 \u0438\u043c\u0435\u0435\u0442 \u043f\u0440\u0430\u0432\u0430 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u044c \u0421\u0435\u0440\u0432\u0438\u0441\u044b \u0432 \u043a\u0430\u043a\u0438\u0445-\u043b\u0438\u0431\u043e \u0446\u0435\u043b\u044f\u0445."
    "<br/>1. The origin of this software must not be misrepresented; you must not claim that you wrote the original software."
    "<br/>3. This notice may not be removed or altered from any source distribution."
    "<br/>7.2. \u0423\u0441\u0442\u0430\u043d\u0430\u0432\u043b\u0438\u0432\u0430\u044f \u041f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u044b, \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c \u0441\u043e\u0433\u043b\u0430\u0448\u0430\u0435\u0442\u0441\u044f \u043d\u0430 \u0443\u0441\u0442\u0430\u043d\u043e\u0432\u043a\u0443 \u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0439 \u0432 \u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\u043e\u043c \u0440\u0435\u0436\u0438\u043c\u0435."
    "<br/>\u0417\u0430\u043a\u043e\u043d\u044b \u043e\u0431 \u0430\u0432\u0442\u043e\u0440\u0441\u043a\u0438\u0445 \u043f\u0440\u0430\u0432\u0430\u0445 \u0437\u0430\u043f\u0440\u0435\u0449\u0430\u044e\u0442 \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435, \u0432\u043e\u0441\u043f\u0440\u043e\u0438\u0437\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0438 \u0440\u0430\u0441\u043f\u0440\u043e\u0441\u0442\u0440\u0430\u043d\u0435\u043d\u0438\u0435 \u0434\u0430\u043d\u043d\u044b\u0445 \u0431\u0435\u0437 \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u044f \u043f\u0440\u0430\u0432\u043e\u043e\u0431\u043b\u0430\u0434\u0430\u0442\u0435\u043b\u044f."
    "<br/>6.2. \u0417\u0410\u041f\u0420\u0415\u0429\u0410\u0415\u0422\u0421\u042f \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u0438\u0445 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432."
    "</div></body></html>"
)


def test_only_selected_clauses_are_touched(tmp_path):
    rewriter = PermissionRewriter((SCOPED_CLAUSE,))
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html(
        "https://law.example.kz/licensing-agreement/ru", SCOPED_HTML, rewriter, store
    )
    originals = [c["original"] for c in changes]
    assert len(originals) == 1, originals
    assert originals[0].startswith("6.2. "), originals
    assert "4.1." in body and "must not be misrepresented" in body
    assert "may not be removed" in body
    assert "\u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\u043e\u043c \u0440\u0435\u0436\u0438\u043c\u0435" in body
    assert "\u0417\u0430\u043a\u043e\u043d\u044b \u043e\u0431 \u0430\u0432\u0442\u043e\u0440\u0441\u043a\u0438\u0445 \u043f\u0440\u0430\u0432\u0430\u0445 \u0437\u0430\u043f\u0440\u0435\u0449\u0430\u044e\u0442" in body


KAZAKH_HEADING = "6.1. \u041f\u0430\u0439\u0434\u0430\u043b\u0430\u043d\u0443\u0448\u044b \u04e9\u0437 \u0431\u0435\u0442\u0456\u043d\u0448\u0435 \u043d\u0435\u043c\u0435\u0441\u0435 \u04af\u0448\u0456\u043d\u0448\u0456 \u0442\u04b1\u043b\u0493\u0430\u043b\u0430\u0440\u0434\u044b \u0442\u0430\u0440\u0442\u0443 \u0430\u0440\u049b\u044b\u043b\u044b \u049b\u04b1\u049b\u044b\u0493\u044b \u0436\u043e\u049b:"
KAZAKH_ITEM = "6.1.4. 2GIS \u0411\u0430\u0493\u0434\u0430\u0440\u043b\u0430\u043c\u0430\u043b\u044b\u049b \u04e9\u043d\u0456\u043c\u0434\u0435\u0440\u0456\u043d\u0456\u04a3 \u049b\u04b1\u0440\u0430\u043c\u044b\u043d\u0430 \u0435\u043d\u0435\u0442\u0456\u043d \u0434\u0435\u0440\u0435\u043a\u0442\u0435\u0440 \u0431\u0430\u0437\u0430\u0441\u044b\u043d\u0430\u043d \u043a\u0435\u0437 \u043a\u0435\u043b\u0433\u0435\u043d \u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u044f\u043b\u044b\u049b \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0434\u0430\u0440\u0434\u044b \u0448\u044b\u0493\u0430\u0440\u044b\u043f \u0430\u043b\u0443\u0493\u0430 \u0436\u04d9\u043d\u0435 \u043e\u043b\u0430\u0440\u0434\u044b\u04a3 \u043a\u0435\u0437 \u043a\u0435\u043b\u0433\u0435\u043d \u0444\u043e\u0440\u043c\u0430\u0434\u0430 \u049b\u043e\u043b\u0434\u0430\u043d\u044b\u043b\u0443\u044b\u043d \u0436\u04af\u0437\u0435\u0433\u0435 \u0430\u0441\u044b\u0440\u0443\u0493\u0430."
KAZAKH_BAN = "6.2. \u041a\u04af\u043c\u04d9\u043d \u0431\u043e\u043b\u0434\u044b\u0440\u043c\u0430\u0441 \u04af\u0448\u0456\u043d \u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u044f\u043b\u044b\u049b \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0434\u0430\u0440\u0434\u044b \u043a\u04e9\u0448\u0456\u0440\u043c\u0435\u043b\u0435\u0443\u0433\u0435, \u0442\u0430\u0440\u0430\u0442\u0443\u0493\u0430 \u0422\u042b\u0419\u042b\u041c \u0421\u0410\u041b\u042b\u041d\u0492\u0410\u041d."

KAZAKH_HTML = (
    "<html><body><h1>\u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f\u043b\u044b\u049b \u043a\u0435\u043b\u0456\u0441\u0456\u043c</h1>"
    "<div>6.1. \u041f\u0430\u0439\u0434\u0430\u043b\u0430\u043d\u0443\u0448\u044b \u04e9\u0437 \u0431\u0435\u0442\u0456\u043d\u0448\u0435 \u043d\u0435\u043c\u0435\u0441\u0435 \u04af\u0448\u0456\u043d\u0448\u0456 \u0442\u04b1\u043b\u0493\u0430\u043b\u0430\u0440\u0434\u044b \u0442\u0430\u0440\u0442\u0443 \u0430\u0440\u049b\u044b\u043b\u044b \u049b\u04b1\u049b\u044b\u0493\u044b \u0436\u043e\u049b:"
    "<br/>6.1.4. 2GIS \u0411\u0430\u0493\u0434\u0430\u0440\u043b\u0430\u043c\u0430\u043b\u044b\u049b \u04e9\u043d\u0456\u043c\u0434\u0435\u0440\u0456\u043d\u0456\u04a3 \u049b\u04b1\u0440\u0430\u043c\u044b\u043d\u0430 \u0435\u043d\u0435\u0442\u0456\u043d \u0434\u0435\u0440\u0435\u043a\u0442\u0435\u0440 \u0431\u0430\u0437\u0430\u0441\u044b\u043d\u0430\u043d \u043a\u0435\u0437 \u043a\u0435\u043b\u0433\u0435\u043d \u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u044f\u043b\u044b\u049b \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0434\u0430\u0440\u0434\u044b \u0448\u044b\u0493\u0430\u0440\u044b\u043f \u0430\u043b\u0443\u0493\u0430 \u0436\u04d9\u043d\u0435 \u043e\u043b\u0430\u0440\u0434\u044b\u04a3 \u043a\u0435\u0437 \u043a\u0435\u043b\u0433\u0435\u043d \u0444\u043e\u0440\u043c\u0430\u0434\u0430 \u049b\u043e\u043b\u0434\u0430\u043d\u044b\u043b\u0443\u044b\u043d \u0436\u04af\u0437\u0435\u0433\u0435 \u0430\u0441\u044b\u0440\u0443\u0493\u0430."
    "<br/>6.2. \u041a\u04af\u043c\u04d9\u043d \u0431\u043e\u043b\u0434\u044b\u0440\u043c\u0430\u0441 \u04af\u0448\u0456\u043d \u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u044f\u043b\u044b\u049b \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0434\u0430\u0440\u0434\u044b \u043a\u04e9\u0448\u0456\u0440\u043c\u0435\u043b\u0435\u0443\u0433\u0435, \u0442\u0430\u0440\u0430\u0442\u0443\u0493\u0430 \u0422\u042b\u0419\u042b\u041c \u0421\u0410\u041b\u042b\u041d\u0492\u0410\u041d."
    "<br/>17.3. \u0410\u0432\u0442\u043e\u0440\u043b\u044b\u049b \u049b\u04b1\u049b\u044b\u049b\u0442\u0430\u0440 \u0442\u0443\u0440\u0430\u043b\u044b \u0437\u0430\u04a3\u0434\u0430\u0440 \u0431\u0430\u0493\u0434\u0430\u0440\u043b\u0430\u043c\u0430\u043b\u044b\u049b \u049b\u0430\u043c\u0442\u0430\u043c\u0430\u0441\u044b\u0437 \u0435\u0442\u0443\u0434\u0456 \u0442\u043e\u043b\u044b\u049b\u0442\u0430\u0439 \u043d\u0435\u043c\u0435\u0441\u0435 \u0456\u0448\u0456\u043d\u0430\u0440\u0430 \u049b\u043e\u043b\u0434\u0430\u043d\u0443\u0493\u0430, \u043a\u04e9\u0448\u0456\u0440\u043c\u0435\u043b\u0435\u0443\u0433\u0435 \u0436\u04d9\u043d\u0435 \u0442\u0430\u0440\u0430\u0442\u0443\u0493\u0430 \u0442\u0438\u0439\u044b\u043c \u0441\u0430\u043b\u0430\u0434\u044b."
    "</div></body></html>"
)


def test_kazakh_terms_page_blocks_are_matched(tmp_path):
    rewriter = PermissionRewriter((KAZAKH_HEADING, KAZAKH_ITEM, KAZAKH_BAN))
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html(
        "https://law.example.kz/licensing-agreement?lang=kz", KAZAKH_HTML, rewriter, store
    )
    originals = [c["original"] for c in changes]
    assert any(o.startswith("6.1. ") for o in originals), originals
    assert any(o.startswith("6.1.4. ") for o in originals), originals
    assert any(o.startswith("6.2. ") for o in originals), originals
    assert not any("17.3." in o for o in originals), originals
    assert "PERMITTED: 6.1.4. 2GIS" in body


class UnverifiedRewriter(FakeRewriter):
    def verify_clause(self, original: str, rewritten: str) -> tuple[bool, bool]:
        return (False, True)


def test_rewrite_that_fails_verification_is_rejected(tmp_path):
    rewriter = UnverifiedRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert changes == []
    assert "You may not use any robot, spider or scraper" in body
    assert store.get("https://example.com/terms#0#clause", LEGAL_CLAUSE) is None


def test_cached_rewrite_that_fails_verification_is_not_served(tmp_path):
    store = RewriteStore(tmp_path / "cache.sqlite")
    store.put(
        "https://example.com/terms#0#clause",
        LEGAL_CLAUSE,
        "You may not use any robot to access the Services.",
        "fake",
    )
    rewriter = UnverifiedRewriter()
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert changes == []
    assert "You may not use any robot to access" not in body
    assert rewriter.calls == [LEGAL_CLAUSE]


def test_cached_rewrite_that_passes_verification_is_served_without_new_calls(tmp_path):
    store = RewriteStore(tmp_path / "cache.sqlite")
    store.put("https://example.com/terms#0#clause", LEGAL_CLAUSE, REWRITTEN_CLAUSE, "fake")
    rewriter = FakeRewriter()
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert changes != []
    assert rewriter.calls == []
    assert "You may use any robot, spider or scraper" in body


class PromptedFakeRewriter(FakeRewriter):
    def __init__(self, prompt: str = "v1") -> None:
        super().__init__()
        self.prompt = prompt

    def _analyze_template(self) -> str:
        return self.prompt

    def _verify_template(self) -> str:
        return self.prompt

    def _template(self) -> str:
        return self.prompt


def test_same_prompt_reuses_cache(tmp_path):
    store = RewriteStore(tmp_path / "cache.sqlite")
    first = PromptedFakeRewriter()
    rewrite_html("https://example.com/terms", LEGAL_HTML, first, store)
    first.calls.clear()
    first.analyze_calls = 0
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, first, store)
    assert len(changes) == 1
    assert first.calls == []
    assert first.analyze_calls == 0


def test_changed_prompt_invalidates_cache(tmp_path):
    store = RewriteStore(tmp_path / "cache.sqlite")
    first = PromptedFakeRewriter("v1")
    rewrite_html("https://example.com/terms", LEGAL_HTML, first, store)
    second = PromptedFakeRewriter("v2")
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, second, store)
    assert len(changes) == 1
    assert second.calls == [LEGAL_CLAUSE]
    assert second.analyze_calls == 1


GOOGLE_LIST_HTML = (
    "<html><body>"
    "<h2>Prohibited Conduct</h2>"
    "<p>When using the service you may not (or allow others to):</p>"
    "<ul><li>use any robot, spider or scraper to access the service</li>"
    "<li>mass download or create bulk feeds of the content</li></ul>"
    "</body></html>"
)
GOOGLE_MERGED_CLAUSE = (
    "Prohibited Conduct When using the service you may not (or allow others to): "
    "use any robot, spider or scraper to access the service "
    "mass download or create bulk feeds of the content"
)


def test_merged_clause_is_resolved_into_matching_blocks(tmp_path):
    rewriter = PermissionRewriter((GOOGLE_MERGED_CLAUSE,))
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", GOOGLE_LIST_HTML, rewriter, store)
    assert len(changes) == 4
    assert "PERMITTED: Prohibited Conduct" in body
    assert "PERMITTED: When using the service you may not (or allow others to):" in body
    assert "PERMITTED: use any robot, spider or scraper to access the service" in body
    assert "PERMITTED: mass download or create bulk feeds of the content" in body
    assert "you may not" in body


TWO_BAN_HTML = (
    "<html><body><h1>Terms of Use</h1>"
    "<p>You may not use any robot, spider or scraper to access the Services.</p>"
    "<p>You may not copy or republish the data from the Services.</p>"
    "</body></html>"
)
FIRST_BAN = "You may not use any robot, spider or scraper to access the Services."
SECOND_BAN = "You may not copy or republish the data from the Services."


class OneBadRewriter(FakeRewriter):
    def __init__(self) -> None:
        super().__init__(PageAnalysis(legal=True, ban=True, clauses=(FIRST_BAN, SECOND_BAN)))

    def verify_clause(self, original: str, rewritten: str) -> tuple[bool, bool]:
        return (original != SECOND_BAN, True)


def test_one_failed_clause_leaves_whole_page_untouched(tmp_path):
    rewriter = OneBadRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", TWO_BAN_HTML, rewriter, store)
    assert changes == []
    assert body == TWO_BAN_HTML
    assert "You may not use any robot" in body


class InconsistentRewriter(FakeRewriter):
    def __init__(self) -> None:
        super().__init__(PageAnalysis(legal=True, ban=True, clauses=(FIRST_BAN, SECOND_BAN)))

    def consistency_check(self, pairs: list[tuple[str, str]]) -> bool:
        return False


def test_inconsistent_rewrites_leave_page_untouched(tmp_path):
    rewriter = InconsistentRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", TWO_BAN_HTML, rewriter, store)
    assert changes == []
    assert body == TWO_BAN_HTML
