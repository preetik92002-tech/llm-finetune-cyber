"""Build two small training files that differ only in the share of CNA labels.

Why: in the main data, the CNA share is 16% in train but about 62% in the natural test file
(see the label-source limitation in the README). This experiment trains two models on training
sets of the same size and the same class balance, one with a low CNA share and one with a high
CNA share, to see if the share changes the NVD and CNA scores.

  severity_train_cna16.jsonl  about 16% CNA labels (like the main training set)
  severity_train_cna50.jsonl  50% CNA labels

How the sets are made (all steps are seeded):
  - Input: data/processed/severity_train.jsonl. No other file is read, and no test or
    validation example is used, so there is no leakage.
  - Per class, the same number of examples (default 400), so the class balance is equal.
  - Per class and source, the examples are shuffled once. A smaller group is the FIRST part of
    the larger one (nested), so the two sets share most of their examples and differ mainly
    in the share of CNA labels.
  - If a class has too few examples of a source, the script stops and says so.

Output (in data/processed/ablation/, ignored by git, rebuilt by this script):
  severity_train_cna16.jsonl, severity_train_cna50.jsonl, stats_label_source_sets.json

Usage:
    python src/make_label_source_sets.py
"""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
OUT_DIR = PROCESSED / "ablation"
LABELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--per-class", type=int, default=400, help="examples per class in each set")
    parser.add_argument("--low-share", type=float, default=0.16, help="CNA share of the control set")
    parser.add_argument("--high-share", type=float, default=0.50, help="CNA share of the high-CNA set")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    # 1. Read the training file and group the lines by class and source.
    groups = {}
    for line in open(PROCESSED / "severity_train.jsonl", encoding="utf-8"):
        row = json.loads(line)
        meta = row.get("meta") or {}
        if not meta.get("cvss_source"):
            raise SystemExit("severity_train.jsonl has no 'meta' field. Rebuild the dataset first (see docs/run-sheet.md).")
        groups.setdefault((row["messages"][-1]["content"], meta["cvss_source"]), []).append(line)

    # 2. Shuffle each group once with a fixed seed. Smaller sets take the first lines (nested sets).
    rng = random.Random(args.seed)
    for key in sorted(groups):
        rng.shuffle(groups[key])

    # 3. Build both sets.
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = {"seed": args.seed, "per_class": args.per_class, "source_file": "data/processed/severity_train.jsonl", "sets": {}}
    for name, share in (("cna16", args.low_share), ("cna50", args.high_share)):
        n_cna = round(args.per_class * share)
        n_nvd = args.per_class - n_cna
        lines = []
        for label in LABELS:
            for source, need in (("cna", n_cna), ("nvd", n_nvd)):
                have = len(groups.get((label, source), []))
                if have < need:
                    raise SystemExit(f"Not enough examples: class {label}, source {source}: need {need}, have {have}. "
                                     "Lower --per-class or the CNA share.")
                lines += groups[(label, source)][:need]
        random.Random(args.seed + 1).shuffle(lines)  # mix classes and sources
        path = OUT_DIR / f"severity_train_{name}.jsonl"
        path.write_text("".join(lines), encoding="utf-8")
        counts = Counter()
        for line in lines:
            row = json.loads(line)
            counts[(row["messages"][-1]["content"], row["meta"]["cvss_source"])] += 1
        stats["sets"][name] = {
            "file": f"data/processed/ablation/{path.name}", "examples": len(lines),
            "cna_examples": sum(v for (l, s), v in counts.items() if s == "cna"),
            "cna_share": sum(v for (l, s), v in counts.items() if s == "cna") / len(lines),
            "per_class_and_source": {f"{l}/{s}": v for (l, s), v in sorted(counts.items())},
        }
        print(f"{path.name}: {len(lines)} examples, CNA share {stats['sets'][name]['cna_share']:.3f}")
    (OUT_DIR / "stats_label_source_sets.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(f"Saved the sets and the stats in {OUT_DIR}")


if __name__ == "__main__":
    main()
