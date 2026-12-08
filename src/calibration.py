"""Calibration of the severity predictions: expected calibration error and a reliability chart.

A model is well calibrated if "70% sure" answers are right about 70% of the time.

Input: a predictions file from src/evaluate.py that was run with --save-label-probs.
Each severity line then has "label_probs": the probability of each of the four labels
(from the first token of the label, rescaled to add up to 1).

For every example with a readable prediction:
  confidence = the probability of the label that the model answered
  correct    = the answer equals the gold label
The examples are split into 10 equal-width confidence bins. In each bin the script compares
the mean confidence with the real accuracy.
  ECE (expected calibration error) = sum over bins of (bin size / total) x |accuracy - confidence|
Lower is better. 0 means perfectly calibrated.

Limits (also in docs/evaluation-protocol.md):
  - The confidence comes from the first token of the label only.
  - Unreadable outputs are left out and counted separately.
  - ECE depends on the number of bins and is noisy on small test files.

Usage:
    python src/calibration.py --predictions results/finetuned_05b_probs_predictions.jsonl --name finetuned_05b
Output: results/calibration_<name>.json and results/<name>_<test file>_reliability.png
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
N_BINS = 10


def bin_index(confidence, n_bins=N_BINS):
    """0 for [0, 0.1), 1 for [0.1, 0.2), ... The value 1.0 goes into the last bin."""
    return min(int(confidence * n_bins), n_bins - 1)


def calibration(confidences, correct, n_bins=N_BINS):
    """ECE and the table of bins for lists of confidences (0..1) and True/False answers."""
    n = len(confidences)
    bins = [{"low": i / n_bins, "high": (i + 1) / n_bins, "count": 0, "confidence_sum": 0.0, "correct": 0} for i in range(n_bins)]
    for conf, ok in zip(confidences, correct):
        b = bins[bin_index(conf, n_bins)]
        b["count"] += 1
        b["confidence_sum"] += conf
        b["correct"] += int(ok)
    ece = 0.0
    table = []
    for b in bins:
        if b["count"]:
            acc, conf = b["correct"] / b["count"], b["confidence_sum"] / b["count"]
            ece += b["count"] / n * abs(acc - conf)
            table.append({"low": b["low"], "high": b["high"], "count": b["count"], "accuracy": acc, "mean_confidence": conf})
    return ece, table


def plot_reliability(table, ece, title, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="perfect calibration")
    ax.bar([(r["low"] + r["high"]) / 2 for r in table], [r["accuracy"] for r in table],
           width=1 / N_BINS * 0.9, alpha=0.8, label="accuracy in the bin")
    for r in table:
        ax.text((r["low"] + r["high"]) / 2, r["accuracy"] + 0.01, str(r["count"]), ha="center", fontsize=7)
    ax.set_xlabel("Confidence")
    ax.set_ylabel("Accuracy")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.set_title(f"{title}\nECE = {ece:.3f} (numbers above bars = examples in the bin)", fontsize=9)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()

    by_file = {}
    for line in open(args.predictions, encoding="utf-8"):
        row = json.loads(line)
        if row.get("task") == "severity":
            by_file.setdefault(row["test_file"], []).append(row)
    if not by_file:
        raise SystemExit("No severity predictions in this file.")

    results = {"predictions_file": args.predictions, "bins": N_BINS, "tests": {}}
    for test_file, rows in sorted(by_file.items()):
        with_probs = [r for r in rows if r.get("label_probs")]
        if not with_probs:
            raise SystemExit(f"'{test_file}' has no label_probs. Run evaluate.py with --save-label-probs.")
        usable = [r for r in with_probs if r["pred"] in r["label_probs"]]
        confidences = [r["label_probs"][r["pred"]] for r in usable]
        correct = [r["pred"] == r["gold"] for r in usable]
        ece, table = calibration(confidences, correct)
        results["tests"][test_file] = {
            "n_examples": len(rows), "n_used": len(usable), "n_unparseable_left_out": len(with_probs) - len(usable),
            "accuracy_on_used": sum(correct) / len(correct), "mean_confidence": sum(confidences) / len(confidences),
            "ece": ece, "bins": table,
            "mean_label_mass": sum(r.get("label_mass", 0.0) for r in with_probs) / len(with_probs),
        }
        print(f"{test_file}: used {len(usable)} of {len(rows)}, accuracy {sum(correct) / len(correct):.3f}, "
              f"mean confidence {sum(confidences) / len(confidences):.3f}, ECE {ece:.3f}")
        plot_path = ROOT / "results" / f"{args.name}_{test_file}_reliability.png"
        plot_path.parent.mkdir(exist_ok=True)
        plot_reliability(table, ece, f"{args.name}: {test_file}", plot_path)
        print(f"  chart: {plot_path}")

    out = ROOT / "results" / f"calibration_{args.name}.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
