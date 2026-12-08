"""Two simple baselines that need no model: "majority class" and "always MEDIUM".

Why two, and why validation: the train file is class-balanced on purpose, so three
labels tie for "most frequent" there. The natural validation file keeps the real mix of
labels, so its most frequent label is a meaningful choice.

  majority_of_natural_validation  always answer the most frequent label of severity_val.jsonl
  always_medium                   always answer MEDIUM (clearly labelled, so the choice is visible)

Both are measured on severity_test.jsonl and severity_test_balanced.jsonl, with the same
numbers as the other baselines: accuracy and macro-F1 for all samples, NVD labels only and
CNA labels only (with sample counts).

Output: results/baseline_majority.json

Usage:
    python src/baseline_majority.py
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from baseline_tfidf import PROCESSED, ROOT, evaluate, read_split  # same helpers as the TF-IDF baseline

TEST_FILES = ["severity_test.jsonl", "severity_test_balanced.jsonl"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "results" / "baseline_majority.json"), help="where to save the result")
    args = parser.parse_args()

    # 1. Find the most frequent label of the natural validation file.
    val_path = PROCESSED / "severity_val.jsonl"
    if not val_path.exists() or not val_path.stat().st_size:
        raise SystemExit(f"{val_path} is missing or empty. Run src/build_cve_dataset.py first.")
    _, val_labels, _, _ = read_split(val_path)
    counts = Counter(val_labels)
    majority = counts.most_common(1)[0][0]
    print(f"Validation label counts: {dict(counts)}")
    print(f"Most frequent validation label: {majority}")

    # 2. Each baseline is a function that gives the same answer for every text.
    baselines = {
        "majority_of_natural_validation": majority,
        "always_medium": "MEDIUM",
    }

    # 3. Measure both baselines on both test files.
    result = {
        "note": ("These baselines ignore the text. A model must beat them to show it learned something. "
                 "The train file is class-balanced, so the majority label comes from the natural validation file."),
        "validation_label_counts": dict(counts),
        "baselines": {},
    }
    for name, label in baselines.items():
        result["baselines"][name] = {"predicts": label, "tests": {}}
        for test_name in TEST_FILES:
            path = PROCESSED / test_name
            if not path.exists() or not path.stat().st_size:
                result["baselines"][name]["tests"][test_name] = {"note": "file is missing or empty"}
                continue
            r = evaluate(lambda texts, label=label: [label] * len(texts), path)
            r.pop("_rows", None)  # per-example rows are not needed for these simple baselines
            result["baselines"][name]["tests"][test_name] = r
            print(f"{name} (always {label}) on {test_name}: n={r['all']['n']}, "
                  f"accuracy {r['all']['accuracy']:.3f}, macro-F1 {r['all']['macro_f1']:.3f}")

    # 4. Save.
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
