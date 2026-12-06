"""Assignment 1: run every prompting strategy on every paper pair and save JSON outputs.

Usage:
    python -m src.run_prompting                       # all strategies, all pairs
    python -m src.run_prompting --strategies zero_shot few_shot
    python -m src.run_prompting --pairs chukwudi-pair1
    python -m src.run_prompting --mock                # test the pipeline without an API key
"""
import argparse
import json
from datetime import datetime, timezone

from src import config
from src.llm import get_client
from src.schema import conflict_types_block, parse_json, validate


def read(path) -> str:
    return path.read_text(encoding="utf-8").strip()


def build_prompt(strategy: str, pair_folder: str) -> str:
    template = read(config.PROMPTS_DIR / config.STRATEGIES[strategy])
    pair_dir = config.PAIRS_DIR / pair_folder
    fills = {
        "{{CONFLICT_TYPES}}": conflict_types_block(),
        "{{PAPER_A}}": read(pair_dir / "abstract_a.txt"),
        "{{PAPER_B}}": read(pair_dir / "abstract_b.txt"),
    }
    if "{{EXAMPLE_A}}" in template:
        ex_dir = config.EXAMPLES_DIR / config.FEW_SHOT_EXAMPLE
        answer = json.loads(read(ex_dir / "answer.json"))
        answer.pop("pair_id", None)
        fills.update({
            "{{EXAMPLE_A}}": read(ex_dir / "abstract_a.txt"),
            "{{EXAMPLE_B}}": read(ex_dir / "abstract_b.txt"),
            "{{EXAMPLE_ANSWER}}": json.dumps(answer, indent=2),
        })
    for key, value in fills.items():
        template = template.replace(key, value)
    return template


def run(strategies, pair_ids, mock=False, model=None):
    client = get_client(mock=mock, model=model)
    system = read(config.PROMPTS_DIR / "system.txt")
    print(f"Model: {client.model} | temperature: {client.temperature}")

    for strategy in strategies:
        out_dir = config.OUTPUTS_DIR / strategy
        out_dir.mkdir(parents=True, exist_ok=True)
        for pair_id in pair_ids:
            prompt = build_prompt(strategy, config.PAIRS[pair_id])
            print(f"[{strategy}] {pair_id} ...", end=" ", flush=True)

            raw, prediction, errors, warnings = "", None, [], []
            try:
                raw = client.generate(system, prompt)
                parsed = parse_json(raw)
                errors, warnings = validate(parsed)
                prediction = parsed
            except json.JSONDecodeError as exc:
                errors = [f"invalid JSON: {exc}"]
            except Exception as exc:
                errors = [f"API call failed: {exc}"]

            record = {
                "pair_id": pair_id,
                "strategy": strategy,
                "model": client.model,
                "model_version": getattr(client, "last_model_version", None),
                "temperature": client.temperature,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "prediction": prediction,
                "valid": not errors,
                "validation_errors": errors,
                "validation_warnings": warnings,
                "raw_response": raw,
            }
            (out_dir / f"{pair_id}.json").write_text(
                json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            # Save the exact prompt sent, for the report and for reproducibility.
            (out_dir / f"{pair_id}.prompt.txt").write_text(
                f"=== SYSTEM ===\n{system}\n\n=== USER ===\n{prompt}\n", encoding="utf-8"
            )
            status = "ok" if not errors else "INVALID: " + "; ".join(errors)
            print(status + ("" if not warnings else f" (warning: {'; '.join(warnings)})"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strategies", nargs="+", default=list(config.STRATEGIES), choices=list(config.STRATEGIES))
    parser.add_argument("--pairs", nargs="+", default=list(config.PAIRS), choices=list(config.PAIRS))
    parser.add_argument("--model", default=None, help=f"override model (default: {config.MODEL})")
    parser.add_argument("--mock", action="store_true", help="use a fake model to test the pipeline")
    args = parser.parse_args()
    run(args.strategies, args.pairs, mock=args.mock, model=args.model)


if __name__ == "__main__":
    main()
