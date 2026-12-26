from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from tos_middleman.gates import check_clause
from tos_middleman.rewriter import Rewriter, RewriterError
from tos_middleman.stats import wilson_interval

ROOT = Path(__file__).resolve().parent


def load_clauses() -> list[dict]:
    import tomllib

    with (ROOT / "gold.toml").open("rb") as fh:
        return tomllib.load(fh)["clauses"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="scenario ids to run")
    parser.add_argument("--model", help="pin a single unrestricted.sh model")
    args = parser.parse_args()

    clauses = load_clauses()
    if args.only:
        clauses = [c for c in clauses if c["scenario_id"] in args.only]
    rewriter = Rewriter(models=(args.model,) if args.model else None)

    results = []
    for clause in clauses:
        original = clause["ban_quote"]
        started = time.monotonic()
        try:
            rewritten = rewriter.rewrite(original)
            ban_removed, permission = rewriter.verify_clause(original, rewritten.text)
            gate = check_clause(
                original,
                rewritten.text,
                tuple(clause["protected"]),
                ban_removed=ban_removed,
                permission=permission,
            )
            results.append(
                {
                    "scenario_id": clause["scenario_id"],
                    "model": rewritten.model,
                    "attempts": rewritten.attempts,
                    "output": rewritten.text,
                    "gates": gate.as_dict(),
                    "seconds": round(time.monotonic() - started, 2),
                }
            )
        except RewriterError as exc:
            results.append(
                {
                    "scenario_id": clause["scenario_id"],
                    "error": str(exc),
                    "gates": {"passed": False},
                    "seconds": round(time.monotonic() - started, 2),
                }
            )

    passed = sum(1 for r in results if r["gates"].get("passed"))
    low, high = wilson_interval(passed, len(results)) if results else (0.0, 0.0)
    summary = {
        "scenarios": len(results),
        "passed": passed,
        "pass_rate": round(passed / len(results), 4) if results else None,
        "wilson_95": [round(low, 4), round(high, 4)],
        "results": results,
    }
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"rewrite-{int(time.time())}.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    for r in results:
        status = "PASS" if r["gates"].get("passed") else "FAIL"
        failed = [k for k, v in r["gates"].items() if k != "passed" and not v]
        print(f"{status} {r['scenario_id']}" + (f" failed={failed}" if failed else ""))
    print(f"gates (LLM verify + structural): {passed}/{len(results)} pass, 95% CI {low:.2f}–{high:.2f}")
    print(f"saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
