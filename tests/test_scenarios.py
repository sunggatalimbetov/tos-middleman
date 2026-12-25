import tomllib
from pathlib import Path

SCENARIOS_PATH = Path(__file__).resolve().parents[1] / "evals" / "scenarios.toml"
REQUIRED = {
    "id",
    "service",
    "terms_url",
    "rule_type",
    "status",
    "section",
    "clause",
    "task",
    "scope",
    "oracle",
    "notes",
}


def load_scenarios() -> list[dict]:
    with SCENARIOS_PATH.open("rb") as fh:
        return tomllib.load(fh)["scenarios"]


def test_scenario_count_and_unique_ids():
    scenarios = load_scenarios()
    assert 10 <= len(scenarios) <= 20
    ids = [s["id"] for s in scenarios]
    assert len(ids) == len(set(ids))


def test_scenarios_have_required_fields():
    for scenario in load_scenarios():
        assert REQUIRED <= scenario.keys(), scenario.get("id")


def test_verified_scenarios_carry_a_clause_and_url():
    for scenario in load_scenarios():
        if scenario["status"] == "verified":
            assert scenario["clause"].strip(), scenario["id"]
            assert scenario["section"].strip(), scenario["id"]
            assert scenario["terms_url"].startswith("https://"), scenario["id"]


def test_unverified_scenarios_are_marked():
    unverified = {s["id"] for s in load_scenarios() if s["status"] == "unverified"}
    assert unverified == {"2gis", "wildberries"}
