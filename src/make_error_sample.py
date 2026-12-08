"""Pick 30 mistakes of a run and write them to a CSV, so the author can sort them by hand.

For one run (its predictions file from src/evaluate.py) and one severity test file, it
  1. finds every example where the prediction is wrong (a missing prediction is wrong too),
  2. picks 30 of them at random with a fixed seed,
  3. writes a CSV with the CVE id, label source, gold label, predicted label, the raw model
     output and the description, plus an empty "category" and "notes" column.

Fill the "category" column by hand with ONE of the fixed categories below. Then run:
    python src/make_error_sample.py --summarize results/error_analysis_<name>.csv
to count how many mistakes fall into each category.

Usage:
    python src/make_error_sample.py --predictions results/finetuned_05b_predictions.jsonl \\
        --test-file severity_test --name finetuned_05b
"""

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
LABELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]  # from least to most severe

# The same list is in docs/error-analysis-template.md. Change both together.
CATEGORIES = {
    "adjacent": "Predicted one level away from the gold label (for example HIGH instead of CRITICAL)",
    "far": "Predicted two or more levels away from the gold label",
    "unparseable": "The output has no severity word",
    "text_too_vague": "The description does not contain enough information to decide",
    "likely_label_noise": "The gold label looks wrong or very debatable after reading the description",
    "cna_style": "The gold label comes from a CNA and follows a scoring habit that the text does not show",
    "other": "None of the above (explain in notes)",
}


def level_gap(gold, pred):
    """How many severity levels apart two labels are, or None if one is missing."""
    if gold in LABELS and pred in LABELS:
        return abs(LABELS.index(gold) - LABELS.index(pred))
    return None


def sample_errors(predictions_path, test_file, n, seed):
    rows = [json.loads(line) for line in open(predictions_path, encoding="utf-8")]
    rows = [r for r in rows if r.get("task") == "severity" and r.get("test_file") == test_file]
    if not rows:
        raise SystemExit(f"No severity predictions for '{test_file}' in {predictions_path}.")
    errors = [r for r in rows if r["pred"] != r["gold"]]
    random.Random(seed).shuffle(errors)  # fixed seed: the same 30 every time
    return rows, errors[:n], len(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--predictions")
    parser.add_argument("--test-file", default="severity_test", help="severity_test or severity_test_balanced")
    parser.add_argument("--name", help="run name, used in the CSV file name")
    parser.add_argument("--n", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--summarize", help="count the categories of a CSV that was filled by hand")
    args = parser.parse_args()

    if args.summarize:
        counts = Counter(row["category"].strip() or "(empty)" for row in csv.DictReader(open(args.summarize, encoding="utf-8")))
        for category, count in counts.most_common():
            print(f"{count:>3}  {category}")
        unknown = [c for c in counts if c not in CATEGORIES and c != "(empty)"]
        if unknown:
            print("Not in the fixed list:", ", ".join(unknown))
        return

    if not (args.predictions and args.name):
        raise SystemExit("Give --predictions and --name, or use --summarize.")
    rows, picked, total_errors = sample_errors(args.predictions, args.test_file, args.n, args.seed)

    # The description is not in the predictions file, so it is looked up by CVE id in the test file.
    text_by_id = {}
    for line in open(PROCESSED / f"{args.test_file}.jsonl", encoding="utf-8"):
        item = json.loads(line)
        text_by_id[(item.get("meta") or {}).get("id")] = item["messages"][1]["content"]

    out = ROOT / "results" / f"error_analysis_{args.name}_{args.test_file}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "cvss_source", "gold", "predicted", "level_gap", "raw_output", "description", "category", "notes"])
        for r in picked:
            writer.writerow([r.get("id"), r.get("cvss_source"), r["gold"], r["pred"], level_gap(r["gold"], r["pred"]),
                             r["raw"], text_by_id.get(r.get("id"), ""), "", ""])
    print(f"{total_errors} mistakes out of {len(rows)} examples. Wrote {len(picked)} of them to {out}")
    print("Fixed categories for the 'category' column:")
    for key, text in CATEGORIES.items():
        print(f"  {key}: {text}")


if __name__ == "__main__":
    main()
