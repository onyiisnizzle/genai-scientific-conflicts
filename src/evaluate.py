"""Compare model outputs with the gold labels and build the results table.

Two steps:
  1. python -m src.evaluate
     Writes results/a1_scores.csv. conflict_type is checked automatically.
     Fill in the manual columns yourself:
       claim_match        yes / partial / no
       explanation_score  1 (wrong) to 5 (as good as the gold explanation)
       notes              anything worth mentioning in the report
     Re-running keeps whatever you have already filled in.
  2. python -m src.evaluate
     Run again after filling in the CSV to regenerate results/a1_results_table.md.
"""
import csv
import json

from src import config

MANUAL = ("claim_match", "explanation_score", "notes")
COLUMNS = (
    "pair_id", "strategy", "valid", "gold_type", "pred_type", "type_match",
    *MANUAL, "gold_claim", "pred_claim", "pred_explanation",
)


def load_gold():
    return {
        pid: json.loads((config.GOLD_DIR / f"{pid}.json").read_text(encoding="utf-8"))
        for pid in config.PAIRS
    }


def load_existing(path):
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        return {(r["pair_id"], r["strategy"]): r for r in csv.DictReader(f)}


def build_rows(gold):
    csv_path = config.RESULTS_DIR / "a1_scores.csv"
    existing = load_existing(csv_path)
    rows = []
    for strategy in config.STRATEGIES:
        for pid in config.PAIRS:
            out_file = config.OUTPUTS_DIR / strategy / f"{pid}.json"
            if not out_file.exists():
                continue
            out = json.loads(out_file.read_text(encoding="utf-8"))
            pred = out.get("prediction") or {}
            g = gold[pid]
            row = {
                "pair_id": pid,
                "strategy": strategy,
                "valid": out["valid"],
                "gold_type": g["conflict_type"],
                "pred_type": pred.get("conflict_type", ""),
                "type_match": pred.get("conflict_type") == g["conflict_type"],
                "gold_claim": g["conflicting_claim"],
                "pred_claim": pred.get("conflicting_claim", ""),
                "pred_explanation": pred.get("explanation", ""),
            }
            prev = existing.get((pid, strategy), {})
            for col in MANUAL:
                row[col] = prev.get(col, "")
            rows.append(row)
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return rows, csv_path


def build_table(rows):
    lines = [
        "| Pair | Strategy | Gold type | Predicted type | Type correct | Claim correct | Explanation (1-5) |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['pair_id']} | {r['strategy']} | {r['gold_type']} | {r['pred_type'] or '(invalid)'} | "
            f"{'yes' if str(r['type_match']) == 'True' else 'no'} | {r['claim_match'] or '-'} | "
            f"{r['explanation_score'] or '-'} |"
        )

    lines += ["", "| Strategy | Type accuracy | Claims correct (yes / partial) | Mean explanation score |", "|---|---|---|---|"]
    for strategy in config.STRATEGIES:
        rs = [r for r in rows if r["strategy"] == strategy]
        if not rs:
            continue
        acc = sum(str(r["type_match"]) == "True" for r in rs)
        yes = sum(r["claim_match"].strip().lower() == "yes" for r in rs)
        partial = sum(r["claim_match"].strip().lower() == "partial" for r in rs)
        scores = [float(r["explanation_score"]) for r in rs if r["explanation_score"].strip()]
        mean = f"{sum(scores) / len(scores):.1f}" if scores else "-"
        lines.append(f"| {strategy} | {acc}/{len(rs)} | {yes} / {partial} of {len(rs)} | {mean} |")

    path = config.RESULTS_DIR / "a1_results_table.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main():
    gold = load_gold()
    rows, csv_path = build_rows(gold)
    if not rows:
        print("No outputs found. Run `python -m src.run_prompting` first.")
        return
    table_path = build_table(rows)
    missing = sum(1 for r in rows if not r["explanation_score"].strip())
    print(f"Scores:  {csv_path}")
    print(f"Table:   {table_path}")
    if missing:
        print(f"{missing} rows still need manual scores (claim_match, explanation_score) in the CSV.")


if __name__ == "__main__":
    main()
