from __future__ import annotations

import json
import time
from pathlib import Path

from tos_middleman.classifier import url_hit, visible_text
from tos_middleman.rewriter import Rewriter, RewriterError
from tos_middleman.stats import wilson_interval

ROOT = Path(__file__).resolve().parent


def load_pages() -> list[dict]:
    import tomllib

    with (ROOT / "classifier_gold.toml").open("rb") as fh:
        return tomllib.load(fh)["pages"]


def safe_div(num: int, den: int) -> float | None:
    return num / den if den else None


def wilson(value: float | None, n: int) -> list[float] | None:
    if value is None:
        return None
    return [round(x, 4) for x in wilson_interval(int(round(value * n)), n)]


def main() -> int:
    rewriter = Rewriter()
    pages = load_pages()
    counts = {
        "legal": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "ban": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
    }
    rows = []
    for page in pages:
        html = (ROOT.parent / page["fixture"]).read_text(encoding="utf-8", errors="ignore")
        try:
            analysis = rewriter.analyze_page(visible_text(html))
            predictions = {"legal": analysis.legal, "ban": analysis.ban}
            error = None
        except RewriterError as exc:
            predictions = {"legal": None, "ban": None}
            error = str(exc)
        row = {
            "id": page["id"],
            "expected": {"legal": page["legal"], "ban": page["ban"]},
            "predicted": predictions,
            "url_hit": url_hit(page["url"]),
        }
        if error:
            row["error"] = error
        for key, predicted in predictions.items():
            expected = page[key]
            bucket = "tp" if expected and predicted else "fn" if expected else "fp" if predicted else "tn"
            counts[key][bucket] += 1
        rows.append(row)

    summary: dict = {"pages": len(pages), "rows": rows}
    for key in ("legal", "ban"):
        c = counts[key]
        precision = safe_div(c["tp"], c["tp"] + c["fp"])
        recall = safe_div(c["tp"], c["tp"] + c["fn"])
        summary[key] = {
            **c,
            "precision": precision,
            "precision_wilson_95": wilson(precision, c["tp"] + c["fp"]),
            "recall": recall,
            "recall_wilson_95": wilson(recall, c["tp"] + c["fn"]),
        }

    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"classifier-{int(time.time())}.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    for row in rows:
        wrong = [
            f"{k}: expected {row['expected'][k]} got {row['predicted'][k]}"
            for k in ("legal", "ban")
            if row["expected"][k] != row["predicted"][k]
        ]
        if row.get("error"):
            wrong.append(f"error: {row['error']}")
        mark = "ok " if not wrong else "FAIL"
        print(f"{mark} {row['id']:20} legal={row['predicted']['legal']} ban={row['predicted']['ban']}" + (f"  {'; '.join(wrong)}" if wrong else ""))
    for key in ("legal", "ban"):
        print(f"{key}: precision={summary[key]['precision']} recall={summary[key]['recall']}")
    print(f"saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
