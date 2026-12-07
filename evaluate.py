"""Compare model outputs with the gold labels and write evaluation/results.md and results.csv.

conflict_type is checked automatically (exact match with the gold label).
claim_correct and explanation_score (1-5) are manual judgements read from evaluation/manual_scores.csv.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    manual = {(r["pair_id"], r["strategy"]): r
              for r in csv.DictReader(open(ROOT / "evaluation" / "manual_scores.csv", encoding="utf-8"))}
    rows = []
    for out_file in sorted((ROOT / "outputs").glob("*/*.json")):
        out = json.loads(out_file.read_text(encoding="utf-8"))
        gold = json.loads((ROOT / "gold_labels" / f"{out['pair_id']}.json").read_text(encoding="utf-8"))
        m = manual.get((out["pair_id"], out["strategy"]), {})
        rows.append({
            "pair_id": out["pair_id"],
            "strategy": out["strategy"],
            "gold_type": gold["conflict_type"],
            "model_type": out["conflict_type"],
            "type_correct": "yes" if out["conflict_type"] == gold["conflict_type"] else "no",
            "claim_correct": m.get("claim_correct", "?"),
            "explanation_score": m.get("explanation_score", "?"),
            "note": m.get("note", ""),
        })
    rows.sort(key=lambda r: (r["strategy"] != "zero_shot", r["pair_id"]))

    with open(ROOT / "evaluation" / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    lines = ["| Pair | Strategy | Gold type | Model type | Type ok | Claim ok | Expl. (1-5) |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['pair_id']} | {r['strategy']} | {r['gold_type']} | {r['model_type']} | "
                     f"{r['type_correct']} | {r['claim_correct']} | {r['explanation_score']} |")
    lines.append("")
    for s in sorted({r["strategy"] for r in rows}):
        sub = [r for r in rows if r["strategy"] == s]
        t = sum(r["type_correct"] == "yes" for r in sub)
        c = sum(r["claim_correct"] == "yes" for r in sub)
        e = sum(float(r["explanation_score"]) for r in sub) / len(sub)
        lines.append(f"- **{s}**: type {t}/{len(sub)}, claim {c}/{len(sub)}, mean explanation {e:.2f}")
    (ROOT / "evaluation" / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
