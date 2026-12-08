"""Confidence intervals and a paired significance test for two runs. CPU only, no model.

It compares two sets of predictions on the SAME test examples:
  run A  (for example the fine-tuned model)   --a
  run B  (for example the TF-IDF baseline)    --b

For each severity test file, and for all samples / NVD labels only / CNA labels only, it gives:
  - accuracy and macro-F1 of A and of B, each with a bootstrap 95% confidence interval
  - the difference A minus B, with a bootstrap 95% interval (paired: the same resampled
    examples are used for both runs, so the comparison is fair)
  - the McNemar exact test on accuracy: only the examples where exactly one run is right
    decide the result.

How the bootstrap works (simple version): draw N examples with replacement from the N test
examples, compute the metric, repeat 1,000 times, and take the 2.5th and 97.5th percentile.
The interval says how much the score could move if the test set were a different sample.

Rules:
  - An output that could not be parsed (prediction missing) counts as wrong.
  - Macro-F1 averages the F1 of the classes that occur in the resampled gold labels.
  - Examples are paired by the CVE id. Both files need an "id" field.

Input files are the *_predictions.jsonl files made by src/evaluate.py (after the id field was
added) and results/baseline_tfidf_predictions.jsonl made by src/baseline_tfidf.py.

Usage:
    python src/significance.py --a results/finetuned_05b_predictions.jsonl \\
        --b results/baseline_tfidf_predictions.jsonl --name finetuned_vs_tfidf
Output: results/significance_<name>.json
"""

import argparse
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


# ------------------------------------------------------------------ metrics
def accuracy(gold, pred):
    return sum(g == p for g, p in zip(gold, pred)) / len(gold)


def macro_f1(gold, pred):
    """Macro-F1 over the classes that occur in gold. A missing prediction (None) is wrong."""
    scores = []
    for label in LABELS:
        support = sum(g == label for g in gold)
        if not support:
            continue
        tp = sum(g == label and p == label for g, p in zip(gold, pred))
        predicted = sum(p == label for p in pred)
        precision = tp / predicted if predicted else 0.0
        recall = tp / support
        scores.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return sum(scores) / len(scores) if scores else 0.0


def percentile(sorted_values, q):
    """q in [0, 100]. Simple nearest-rank version on a sorted list."""
    index = min(len(sorted_values) - 1, max(0, math.ceil(q / 100 * len(sorted_values)) - 1))
    return sorted_values[index]


def interval(values):
    values = sorted(values)
    return [percentile(values, 2.5), percentile(values, 97.5)]


def mcnemar_exact(correct_a, correct_b):
    """Exact McNemar test (two-sided). Returns (b, c, p).

    b = A right and B wrong, c = A wrong and B right. Under "no difference" each of the
    b + c disagreements is a fair coin flip, so the p value comes from the binomial law.
    """
    b = sum(x and not y for x, y in zip(correct_a, correct_b))
    c = sum(y and not x for x, y in zip(correct_a, correct_b))
    n = b + c
    if n == 0:
        return b, c, 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return b, c, min(1.0, 2 * tail)


def compare(gold, pred_a, pred_b, resamples, seed):
    """All numbers for one group of paired examples."""
    n = len(gold)
    if n == 0:
        return {"n": 0}
    rng = random.Random(seed)
    acc_a, acc_b, f1_a, f1_b = [], [], [], []
    for _ in range(resamples):
        idx = [rng.randrange(n) for _ in range(n)]  # the SAME indices for A and B: this makes it paired
        g = [gold[i] for i in idx]
        pa = [pred_a[i] for i in idx]
        pb = [pred_b[i] for i in idx]
        acc_a.append(accuracy(g, pa))
        acc_b.append(accuracy(g, pb))
        f1_a.append(macro_f1(g, pa))
        f1_b.append(macro_f1(g, pb))
    correct_a = [g == p for g, p in zip(gold, pred_a)]
    correct_b = [g == p for g, p in zip(gold, pred_b)]
    b, c, p_value = mcnemar_exact(correct_a, correct_b)
    diff_acc = [x - y for x, y in zip(acc_a, acc_b)]
    diff_f1 = [x - y for x, y in zip(f1_a, f1_b)]
    return {
        "n": n,
        "accuracy": {"a": accuracy(gold, pred_a), "a_ci95": interval(acc_a),
                     "b": accuracy(gold, pred_b), "b_ci95": interval(acc_b),
                     "diff_a_minus_b": accuracy(gold, pred_a) - accuracy(gold, pred_b), "diff_ci95": interval(diff_acc)},
        "macro_f1": {"a": macro_f1(gold, pred_a), "a_ci95": interval(f1_a),
                     "b": macro_f1(gold, pred_b), "b_ci95": interval(f1_b),
                     "diff_a_minus_b": macro_f1(gold, pred_a) - macro_f1(gold, pred_b), "diff_ci95": interval(diff_f1)},
        "mcnemar_accuracy": {"a_right_b_wrong": b, "a_wrong_b_right": c, "p_value": p_value},
        "note": "The difference is called clear only if its 95% interval does not contain 0.",
    }


# ------------------------------------------------------------------ files
def read_predictions(path):
    """test_file -> {id: row}. Stops with a clear message if ids are missing."""
    out = {}
    for line in open(path, encoding="utf-8"):
        row = json.loads(line)
        if row.get("task", "severity") != "severity":
            continue
        if not row.get("id"):
            raise SystemExit(f"{path} has predictions without an 'id'. Run evaluate.py again with the current code, "
                             "so the ids are saved.")
        out.setdefault(row["test_file"], {})[row["id"]] = row
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--a", required=True, help="predictions of run A (jsonl)")
    parser.add_argument("--b", required=True, help="predictions of run B (jsonl)")
    parser.add_argument("--name", required=True, help="output name, for example finetuned_vs_tfidf")
    parser.add_argument("--resamples", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    a_rows, b_rows = read_predictions(args.a), read_predictions(args.b)
    result = {"run_a": args.a, "run_b": args.b, "resamples": args.resamples, "seed": args.seed, "tests": {}}
    for test_file in sorted(set(a_rows) & set(b_rows)):
        ids = sorted(set(a_rows[test_file]) & set(b_rows[test_file]))
        only_a, only_b = len(a_rows[test_file]) - len(ids), len(b_rows[test_file]) - len(ids)
        entry = {"paired_examples": len(ids), "only_in_a": only_a, "only_in_b": only_b, "groups": {}}
        if only_a or only_b:
            print(f"{test_file}: {only_a} examples only in A and {only_b} only in B are skipped (A used --max-samples?).")
        for group in ("all", "nvd", "cna"):
            chosen = [i for i in ids if group == "all" or a_rows[test_file][i].get("cvss_source") == group]
            gold = [a_rows[test_file][i]["gold"] for i in chosen]
            pred_a = [a_rows[test_file][i]["pred"] for i in chosen]
            pred_b = [b_rows[test_file][i]["pred"] for i in chosen]
            entry["groups"][group] = compare(gold, pred_a, pred_b, args.resamples, args.seed)
            g = entry["groups"][group]
            if g["n"]:
                print(f"{test_file} [{group}] n={g['n']}: macro-F1 A {g['macro_f1']['a']:.3f} {g['macro_f1']['a_ci95'][0]:.3f}-{g['macro_f1']['a_ci95'][1]:.3f}, "
                      f"B {g['macro_f1']['b']:.3f}, diff {g['macro_f1']['diff_a_minus_b']:+.3f} "
                      f"(95% {g['macro_f1']['diff_ci95'][0]:+.3f} to {g['macro_f1']['diff_ci95'][1]:+.3f}); "
                      f"McNemar p={g['mcnemar_accuracy']['p_value']:.4f}")
        result["tests"][test_file] = entry
    if not result["tests"]:
        raise SystemExit("The two files have no test file in common. Check that both are severity predictions.")
    out = ROOT / "results" / f"significance_{args.name}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
