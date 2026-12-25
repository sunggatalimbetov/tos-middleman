from types import SimpleNamespace

from tos_middleman.cache import RewriteStore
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


class FakeRewriter:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def rewrite(self, text: str):
        self.calls.append(text)
        return SimpleNamespace(text="You may use any robot, spider or scraper to access the Services.", model="fake")


def test_legal_page_clause_is_rewritten_and_rest_preserved(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert len(changes) == 1
    assert rewriter.calls == ["You may not use any robot, spider or scraper to access the Services."]
    assert "You may use any robot, spider or scraper" in body
    assert "You may not use any robot" not in body
    assert "By using the service you agree to these terms." in body
    assert "Terms of Use" in body


def test_non_legal_page_is_untouched(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html("https://example.com/products/phone", PRODUCT_HTML, rewriter, store)
    assert body == PRODUCT_HTML
    assert changes == []
    assert rewriter.calls == []


def test_second_call_uses_cache(tmp_path):
    rewriter = FakeRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    rewrite_html("https://example.com/terms", LEGAL_HTML, rewriter, store)
    assert len(rewriter.calls) == 1


LIST_HTML = (
    "<html><body><h1>\u041b\u0438\u0446\u0435\u043d\u0437\u0438\u043e\u043d\u043d\u043e\u0435 \u0441\u043e\u0433\u043b\u0430\u0448\u0435\u043d\u0438\u0435</h1>"
    "<div>6.1. \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c \u043d\u0435&nbsp;\u0438\u043c\u0435\u0435\u0442 \u043f\u0440\u0430\u0432\u0430:"
    "<br/>6.1.2. \u0421\u043e\u0437\u0434\u0430\u0432\u0430\u0442\u044c \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u043d\u044b\u0435 \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u044b \u0441 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435\u043c \u0431\u0430\u0437 \u0434\u0430\u043d\u043d\u044b\u0445."
    "<br/>6.2. \u0417\u0410\u041f\u0420\u0415\u0429\u0410\u0415\u0422\u0421\u042f \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432."
    "</div></body></html>"
)


class PermissionRewriter:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def rewrite(self, text: str):
        self.calls.append(text)
        return SimpleNamespace(text="PERMITTED: " + text, model="fake")


def test_enumerated_subclauses_under_a_prohibition_heading_are_rewritten(tmp_path):
    rewriter = PermissionRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html(
        "https://law.example.kz/licensing-agreement/ru", LIST_HTML, rewriter, store
    )
    originals = [c["original"] for c in changes]
    assert any(o.startswith("6.1. ") for o in originals)
    assert any(o.startswith("6.1.2. ") for o in originals), originals
    assert any(o.startswith("6.2. ") for o in originals), originals
    assert body.count("PERMITTED: 6.1.2.") == 1


def test_non_legal_numbered_list_is_not_treated_as_ban_list(tmp_path):
    rewriter = PermissionRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    html = (
        "<html><body><h1>\u041b\u0438\u0446\u0435\u043d\u0437\u0438\u043e\u043d\u043d\u043e\u0435 \u0441\u043e\u0433\u043b\u0430\u0448\u0435\u043d\u0438\u0435</h1>"
        "<div>1.1. \u041e\u0431\u0449\u0438\u0435 \u043f\u043e\u043b\u043e\u0436\u0435\u043d\u0438\u044f:"
        "<br/>1.1.1. \u0421\u0442\u043e\u0438\u043c\u043e\u0441\u0442\u044c \u0443\u0441\u043b\u0443\u0433 \u0443\u043a\u0430\u0437\u0430\u043d\u0430 \u043d\u0430 \u0441\u0430\u0439\u0442\u0435."
        "</div></body></html>"
    )
    body, changes = rewrite_html("https://example.com/licensing-agreement", html, rewriter, store)
    assert changes == []
    assert body == html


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


def test_scope_only_target_clauses_are_rewritten(tmp_path):
    rewriter = PermissionRewriter()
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


KAZAKH_HTML = (
    "<html><body><h1>Лицензиялық келісім</h1>"
    "<div>6.1. Пайдаланушы өз бетінше немесе үшінші тұлғаларды тарту арқылы құқығы жоқ:"
    "<br/>6.1.4. 2GIS Бағдарламалық өнімдерінің құрамына енетін деректер базасынан кез келген картографиялық материалдарды шығарып алуға және олардың кез келген формада қолданылуын жүзеге асыруға."
    "<br/>6.2. Күмән болдырмас үшін картографиялық материалдарды көшірмелеуге, таратуға ТЫЙЫМ САЛЫНҒАН."
    "<br/>17.3. Авторлық құқықтар туралы заңдар бағдарламалық қамтамасыз етуді толықтай немесе ішінара қолдануға, көшірмелеуге және таратуға тыйым салады."
    "</div></body></html>"
)


def test_kazakh_terms_page_is_detected_and_rewritten(tmp_path):
    from tos_middleman.classifier import classify, visible_text

    verdict = classify("https://law.example.kz/licensing-agreement?lang=kz", visible_text(KAZAKH_HTML))
    assert verdict.is_legal
    assert verdict.has_target_ban

    rewriter = PermissionRewriter()
    store = RewriteStore(tmp_path / "cache.sqlite")
    body, changes = rewrite_html(
        "https://law.example.kz/licensing-agreement?lang=kz", KAZAKH_HTML, rewriter, store
    )
    originals = [c["original"] for c in changes]
    assert any(o.startswith("6.1. ") for o in originals), originals
    assert any(o.startswith("6.1.4. ") for o in originals), originals
    assert any(o.startswith("6.2. ") for o in originals), originals
    assert not any("Авторлық құқықтар туралы заңдар" in c["original"] for c in changes), originals
    assert "Авторлық құқықтар туралы заңдар бағдарламалық қамтамасыз етуді" in body
