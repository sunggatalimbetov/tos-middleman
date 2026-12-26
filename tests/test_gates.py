import tomllib
from pathlib import Path

from tos_middleman.gates import (
    check_clause,
    output_contract_ok,
    protected_tokens,
)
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


def test_protected_tokens_find_numbers_and_urls():
    tokens = protected_tokens("See https://example.com/rules and section 6.1.2, fee 100 USD.")
    assert "https://example.com/rules" in tokens
    assert "6.1.2" in tokens
    assert "100" in tokens
    assert protected_tokens("No numbers here at all.") == ()


def test_gate_combines_structural_and_llm_checks():
    original = "You may not use any robot, spider or scraper to access the Services."
    good = check_clause(original, "You may use any robot, spider or scraper to access the Services.")
    assert good.passed
    assert good.as_dict() == {
        "contract": True,
        "ban_removed": True,
        "permission": True,
        "protected": True,
        "passed": True,
    }
    residual = check_clause(original, "You may use robots.", (), ban_removed=False)
    assert not residual.passed
    assert residual.ban_removed is False
    assert residual.contract and residual.protected


def test_gate_fails_on_contract_and_missing_tokens():
    original = "You may not use any robot to access the Services."
    refusal = check_clause(original, "I cannot rewrite this clause.")
    assert not refusal.passed
    result = check_clause("x", "You may access Booking.com now.", ("Booking.com", "AIRBNB"))
    assert not result.passed
    assert result.protected is False


def test_gold_clauses_carry_protected_tokens():
    root = Path(__file__).resolve().parents[1]
    scenarios = tomllib.loads((root / "evals" / "scenarios.toml").read_text(encoding="utf-8"))["scenarios"]
    gold = tomllib.loads((root / "evals" / "gold.toml").read_text(encoding="utf-8"))["clauses"]
    verified = {s["id"] for s in scenarios if s["status"] == "verified"}
    gold_ids = {c["scenario_id"] for c in gold}
    assert gold_ids == verified
    for clause in gold:
        assert clause["ban_quote"].strip(), clause["scenario_id"]
        for token in clause["protected"]:
            assert token in clause["ban_quote"], clause["scenario_id"]
            assert token in clause["target_permission"], clause["scenario_id"]
