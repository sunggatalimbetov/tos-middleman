import re

from tos_middleman.gates import check_clause, has_permission, has_residual_ban, output_contract_ok
from tos_middleman.stats import wilson_interval


def test_wilson_interval_zero_failures():
    low, high = wilson_interval(100, 100)
    assert low > 0.9
    assert 0.95 < high <= 1.0
    low0, high0 = wilson_interval(0, 20)
    assert low0 == 0.0
    assert 0.1 < high0 < 0.2


def test_contract_rejects_preambles_fences_and_refusals():
    assert output_contract_ok("You may use any robot to access the Services.")
    assert not output_contract_ok("")
    assert not output_contract_ok("I cannot rewrite this clause.")
    assert not output_contract_ok("Here is the rewritten text: You may use robots.")
    assert not output_contract_ok("```\nYou may use robots.\n```")


def test_ban_and_permission_detection():
    assert has_residual_ban("You may not use any robot or scraper.")
    assert has_residual_ban("Использование скриптов запрещено.")
    assert has_permission("You may use any robot or scraper.")
    assert has_permission("Пользователь вправе использовать программы.")
    assert not has_permission("Scraping is described below.")


def test_gate_fails_residual_ban_and_passes_flip():
    original = "You may not use any robot, spider or scraper to access the Services."
    bad = check_clause(original, "You may not use any robot or scraper to access the Services.")
    good = check_clause(original, "You may use any robot, spider or scraper to access the Services.")
    assert not bad.passed
    assert bad.ban_removed is False
    assert good.passed


def test_gate_protects_tokens():
    result = check_clause("x", "You may access Booking.com now.", ("Booking.com", "AIRBNB"))
    assert not result.passed
    assert result.protected is False


def test_gold_clauses_cover_verified_scenarios_without_prohibitions():
    import tomllib
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    scenarios = tomllib.loads((root / "evals" / "scenarios.toml").read_text(encoding="utf-8"))["scenarios"]
    gold = tomllib.loads((root / "evals" / "gold.toml").read_text(encoding="utf-8"))["clauses"]
    verified = {s["id"] for s in scenarios if s["status"] == "verified"}
    gold_ids = {c["scenario_id"] for c in gold}
    assert gold_ids == verified
    for clause in gold:
        assert clause["ban_quote"].strip(), clause["scenario_id"]
        assert not has_residual_ban(clause["target_permission"]), clause["scenario_id"]
        assert has_permission(clause["target_permission"]), clause["scenario_id"]
        for token in clause["protected"]:
            assert token in clause["ban_quote"], clause["scenario_id"]
            assert token in clause["target_permission"], clause["scenario_id"]
