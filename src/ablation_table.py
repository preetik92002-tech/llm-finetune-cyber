"""Print one markdown table of the ablation runs (Tier 2). Read-only.

For every run in configs/ablations/plan.yaml (in plan order) it reads:
  results/<name>.json                    severity macro-F1 (natural and balanced test), ATT&CK exact match
  results/ablations/train_<name>.json    training time and optimizer steps
  logs/ablation_<name>.log or logs/ablations.log
                                         trainable parameters, as printed by train.py
                                         ("trainable parameters by dtype: {'float32': N}")
A value that is not in these files is shown as "Pending". Nothing is estimated.
Every run has 1 epoch, so the table must not be mixed with the main run (2 epochs).

Usage:
    python src/ablation_table.py
    python src/ablation_table.py --out results/ablation_table.md
"""

import argparse
import ast
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PENDING = "Pending"
TRAINABLE = re.compile(r"trainable parameters by dtype:\s*(\{.*\})")


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def dig(data, *keys):
    for key in keys:
        try:
            data = data[key]
        except (KeyError, IndexError, TypeError):
            return None
    return data


def f3(x):
    return PENDING if x is None else f"{x:.3f}"


def trainable_from_log(name):
    """The last float32 trainable count that train.py printed for this run, or None."""
    own = ROOT / "logs" / f"ablation_{name}.log"
    shared = ROOT / "logs" / "ablations.log"
    if own.exists():
        text = own.read_text(encoding="utf-8", errors="replace")
    elif shared.exists():
        # The shared log holds several runs; take the part from "[name] training" to the next run.
        text = shared.read_text(encoding="utf-8", errors="replace")
        start = text.find(f"[{name}] training")
        if start < 0:
            return None
        nxt = re.search(r"^\[abl_[^\]]+\] training", text[start + 1:], re.M)
        text = text[start: start + 1 + nxt.start()] if nxt else text[start:]
    else:
        return None
    counts = []
    for match in TRAINABLE.finditer(text):
        try:
            by_dtype = ast.literal_eval(match.group(1))
        except (ValueError, SyntaxError):
            continue
        if "float32" in by_dtype:  # the count after train.py casts the adapters to float32
            counts.append(by_dtype["float32"])
    return counts[-1] if counts else None


def minutes(seconds):
    return PENDING if seconds is None else f"{int(seconds // 60)} min {seconds % 60:.1f} s"


def build_table(plan):
    runs = yaml.safe_load((ROOT / plan).read_text(encoding="utf-8"))["runs"]
    lines = [
        "**Ablation runs: every run is 1 epoch** (the main run has 2 epochs and is not in this table). "
        "One seed (42) per run, so small differences may be noise.",
        "",
        "| Run | Group | Rank | Severity examples | Natural macro-F1 | Balanced macro-F1 | ATT&CK exact | Training time | Steps (planned) | Trainable parameters |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for run in runs:
        name = run["name"]
        result = load(ROOT / "results" / f"{name}.json")
        train = load(ROOT / "results" / "ablations" / f"train_{name}.json")
        steps = dig(train, "log_history", -1, "step")
        trainable = trainable_from_log(name)
        lines.append(
            f"| `{name}` | {run['group']} | {run['rank']} | {run['severity_examples']:,} "
            f"| {f3(dig(result, 'severity_tests', 'severity_test', 'by_source', 'all', 'macro_f1'))} "
            f"| {f3(dig(result, 'severity_tests', 'severity_test_balanced', 'by_source', 'all', 'macro_f1'))} "
            f"| {f3(dig(result, 'attack', 'exact_match_accuracy'))} "
            f"| {minutes(dig(train, 'train_runtime_seconds'))} "
            f"| {steps if steps is not None else PENDING} ({run['planned_steps']}) "
            f"| {PENDING if trainable is None else f'{trainable:,}'} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", default="configs/ablations/plan.yaml")
    parser.add_argument("--out", help="also write the table to this file")
    args = parser.parse_args()
    table = build_table(args.plan)
    print(table)
    if args.out:
        (ROOT / args.out).write_text(table, encoding="utf-8")
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
