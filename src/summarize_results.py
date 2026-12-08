"""Print the final result tables from the files in results/.

It reads (a file that does not exist is skipped, and its row says "not run"):
  results/baseline_majority.json   majority and "always MEDIUM" baselines
  results/baseline_tfidf.json      TF-IDF + logistic regression baseline
  results/zeroshot_05b.json        evaluate.py runs: zero-shot, few-shot and fine-tuned
  results/fewshot_05b.json
  results/finetuned_05b.json

It prints the tables and also saves them to results/summary.md. Nothing is computed
from guesses: every number is copied from those files.

Usage:
    python src/summarize_results.py
    python src/summarize_results.py --results-dir results --runs zeroshot_05b fewshot_05b finetuned_05b
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEVERITY_TESTS = [("severity_test", "natural test file"), ("severity_test_balanced", "balanced test file")]
RUN_LABELS = {"zeroshot": "zero-shot base model", "fewshot": "few-shot base model", "finetuned": "fine-tuned model"}
CLASSES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def load(path):
    """Read a JSON file, or return None if it is missing or broken."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def num(value, digits=3):
    return "n/a" if value is None else f"{value:.{digits}f}"


def run_label(run_name):
    for key, label in RUN_LABELS.items():
        if run_name.startswith(key):
            return label
    return run_name


def table(header, rows):
    """A markdown table from a header list and a list of row lists."""
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def severity_row(label, parts, unparseable):
    """One table row from a dict with the groups all / nvd / cna (each: n, accuracy, macro_f1)."""
    g = lambda key: parts.get(key) or {}
    return [label, g("all").get("n", "n/a"), num(g("all").get("accuracy")), num(g("all").get("macro_f1")),
            g("nvd").get("n", "n/a"), num(g("nvd").get("accuracy")), num(g("nvd").get("macro_f1")),
            g("cna").get("n", "n/a"), num(g("cna").get("accuracy")), num(g("cna").get("macro_f1")), unparseable]


def build(results_dir, run_names):
    majority = load(results_dir / "baseline_majority.json")
    tfidf = load(results_dir / "baseline_tfidf.json")
    runs = [(name, load(results_dir / f"{name}.json")) for name in run_names]
    out = ["# Result summary", "",
           "Every number is copied from the files in `results/`. A row that says `not run` has no file yet.", ""]

    # ---- Severity: accuracy and macro-F1, with the NVD and CNA split ----
    header = ["Model", "n", "Accuracy", "Macro-F1", "NVD n", "NVD acc", "NVD F1", "CNA n", "CNA acc", "CNA F1", "Unparseable"]
    for stem, title in SEVERITY_TESTS:
        rows = []
        for key, label in [("majority_of_natural_validation", "majority label of natural validation"),
                           ("always_medium", "always MEDIUM")]:
            entry = ((majority or {}).get("baselines", {}).get(key, {}).get("tests", {}).get(stem + ".jsonl"))
            rows.append(severity_row(label, entry, "-") if entry and "all" in entry else [label, "not run"] + [""] * 9)
        entry = (tfidf or {}).get("tests", {}).get(stem + ".jsonl")
        rows.append(severity_row("TF-IDF + logistic regression", entry, "-") if entry and "all" in entry
                    else ["TF-IDF + logistic regression", "not run"] + [""] * 9)
        for name, data in runs:
            entry = ((data or {}).get("severity_tests", {}).get(stem, {}).get("by_source"))
            if entry:
                rows.append(severity_row(run_label(name), entry, entry["all"].get("unparseable", "n/a")))
            else:
                rows.append([run_label(name), "not run"] + [""] * 9)
        out += [f"## Severity: {title}", "", table(header, rows), ""]

    # ---- Severity: F1 per class (models only) ----
    for stem, title in SEVERITY_TESTS:
        rows = []
        for name, data in runs:
            entry = ((data or {}).get("severity_tests", {}).get(stem, {}).get("by_source", {}).get("all"))
            if entry and entry.get("per_class"):
                rows.append([run_label(name)] + [f"{num(entry['per_class'].get(c, {}).get('f1'))} (n={entry['per_class'].get(c, {}).get('support', 0)})" for c in CLASSES])
            else:
                rows.append([run_label(name), "not run", "", "", ""])
        out += [f"## Severity F1 per class: {title}", "", table(["Model"] + CLASSES, rows), ""]

    # ---- ATT&CK ----
    rows = []
    for name, data in runs:
        a = (data or {}).get("attack")
        rows.append([run_label(name), a["n"], num(a["exact_match_accuracy"]), num(a["parent_accuracy"]), a["unparseable"],
                     a["ids_not_in_our_data"]] if a else [run_label(name), "not run", "", "", "", ""])
    out += ["## ATT&CK technique naming (full test file unless `--max-samples` was used)", "",
            table(["Model", "n", "Exact match", "Parent technique", "Unparseable", "Ids not in our data"], rows), ""]

    # ---- Hallucination check ----
    rows = []
    for name, data in runs:
        h = (data or {}).get("hallucination")
        rows.append([run_label(name), f"{h['gave_a_severity']} of {h['n']}", num(h["hallucination_rate"]), h["looked_like_refusal"]]
                    if h else [run_label(name), "not run", "", ""])
    out += ["## Made-up CVE ids (lower is better)", "",
            table(["Model", "Gave a severity anyway", "Rate", "Answer looked like a refusal"], rows), ""]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", default=str(ROOT / "results"))
    parser.add_argument("--runs", nargs="+", default=["zeroshot_05b", "fewshot_05b", "finetuned_05b"])
    args = parser.parse_args()
    results_dir = Path(args.results_dir)
    text = build(results_dir, args.runs)
    print(text)
    (results_dir / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(f"\nSaved {results_dir / 'summary.md'}")


if __name__ == "__main__":
    main()
