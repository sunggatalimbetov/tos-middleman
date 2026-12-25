from pathlib import Path

import tomllib

from tos_middleman.classifier import classify, visible_text

ROOT = Path(__file__).resolve().parents[1]


def test_classifier_gold_pages_all_correct():
    pages = tomllib.loads((ROOT / "evals" / "classifier_gold.toml").read_text(encoding="utf-8"))["pages"]
    failures = []
    for page in pages:
        fixture = ROOT / page["fixture"]
        if not fixture.exists():
            continue
        html = fixture.read_text(encoding="utf-8", errors="ignore")
        verdict = classify(page["url"], visible_text(html))
        if bool(page["legal"]) != verdict.is_legal or bool(page["ban"]) != verdict.has_target_ban:
            failures.append((page["id"], page["legal"], verdict.is_legal, page["ban"], verdict.has_target_ban))
    assert not failures, failures


def test_single_weak_signal_without_url_hit_is_not_legal():
    verdict = classify("https://example.com/", "By using our site you agree to our cookies content services.")
    assert not verdict.is_legal


def test_russian_terms_page_is_legal_and_has_ban():
    text = "Пользовательское соглашение. Пользователь обязуется не использовать автоматические программы. Запрещено копирование."
    verdict = classify("https://example.com/content/special/agreement", text)
    assert verdict.is_legal
    assert verdict.has_target_ban


def test_legal_page_without_ban_is_not_a_rewrite_target():
    text = "Terms of Service. By using Telegram you agree to these terms. Enjoy our bots and channels."
    verdict = classify("https://telegram.org/tos", text)
    assert verdict.is_legal
    assert not verdict.has_target_ban
