"""OPTIONAL, not part of the plan: build a training file with the natural class mix.

Why: the main training set is class-balanced (about 25% per class), but the natural test
file is 51% MEDIUM. The fine-tuned model answers MEDIUM 253 times for 510 true MEDIUM
examples there. One possible reason (not tested) is the gap between the balanced training
mix and the natural test mix. This set lets one run test it: same size as the reference
run abl_r16_n4000 (4,000 severity examples, 1 epoch), but with the class shares of the
natural test file.

How the set is made (seeded):
  - Target shares: the class counts of data/processed/severity_test.jsonl. Only the
    labels are counted. No test text is read or copied into the training file.
  - Examples: drawn only from data/processed/severity_train.jsonl.
  - That file holds at most 2,000 examples per class. If a class needs more than it has
    (MEDIUM: 51% of 4,000 = 2,040), the class takes all it has and the rest of the
    examples are shared out over the other classes in proportion. The printed shares
    are the real ones.

Output (in data/processed/ablation/, ignored by git, rebuilt by this script):
  severity_train_natural.jsonl, stats_natural_mix_set.json

Usage:
    python src/make_natural_mix_set.py
"""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
OUT_DIR = PROCESSED / "ablation"


def label_of(line):
    return json.loads(line)["messages"][-1]["content"].strip()


def allocate(n, shares, available):
    """Examples per class: as close to n * share as the available examples allow."""
    counts = {}
    left, open_classes = n, dict(shares)
    while open_classes:
        total_share = sum(open_classes.values())
        want = {c: left * s / total_share for c, s in open_classes.items()}
        capped = {c for c in open_classes if want[c] >= available[c]}
        if not capped:
            rounded = {c: int(want[c]) for c in open_classes}
            # give the rounding remainder to the classes with the largest fractions
            for c in sorted(open_classes, key=lambda c: want[c] - rounded[c], reverse=True)[: left - sum(rounded.values())]:
                rounded[c] += 1
            counts.update(rounded)
            break
        for c in capped:
            counts[c] = available[c]
            left -= available[c]
            del open_classes[c]
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=4000, help="severity examples in the set")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    test_counts = Counter(label_of(line) for line in open(PROCESSED / "severity_test.jsonl", encoding="utf-8"))
    shares = {c: v / sum(test_counts.values()) for c, v in test_counts.items()}

    groups = {}
    for line in open(PROCESSED / "severity_train.jsonl", encoding="utf-8"):
        groups.setdefault(label_of(line), []).append(line)
    available = {c: len(groups.get(c, [])) for c in shares}
    if sum(available.values()) < args.n:
        raise SystemExit(f"Only {sum(available.values())} training examples, {args.n} asked.")

    counts = allocate(args.n, shares, available)
    rng = random.Random(args.seed)
    lines = []
    for c in sorted(counts):
        pool = list(groups[c])
        rng.shuffle(pool)
        lines += pool[: counts[c]]
    random.Random(args.seed + 1).shuffle(lines)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "severity_train_natural.jsonl"
    path.write_text("".join(lines), encoding="utf-8")
    stats = {
        "seed": args.seed, "examples": len(lines),
        "source_file": "data/processed/severity_train.jsonl",
        "target_shares_from": "class counts of data/processed/severity_test.jsonl (labels only)",
        "target_share": {c: round(s, 4) for c, s in sorted(shares.items())},
        "available": available,
        "per_class": dict(sorted(counts.items())),
        "real_share": {c: round(v / len(lines), 4) for c, v in sorted(counts.items())},
    }
    (OUT_DIR / "stats_natural_mix_set.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(f"{path.name}: {len(lines)} examples")
    for c in sorted(counts):
        print(f"  {c:<9} {counts[c]:>5}  real share {counts[c] / len(lines):.3f}  (target {shares[c]:.3f}, available {available[c]})")
    print(f"Saved the set and the stats in {OUT_DIR}")


if __name__ == "__main__":
    main()
