"""Collect every reported number of the project, each with the file it comes from (the results ledger).

The script has a fixed list of facts. For each fact it opens the source file, reads the value
and prints one table: group, fact, value, source file, status.
  - status "Done"    the source file exists and holds the value
  - status "Planned" the file does not exist yet (the value is "Pending")
  - status "Draft"   the value exists but is a draft that the author must still review
Nothing is typed by hand and nothing is estimated. A value that is computed from two numbers
(for example a share) says so in the fact name.

Usage:
    python src/collect_results.py                              print the table
    python src/collect_results.py --write docs/results-ledger.md  also write the markdown file

Rule: a number may be reported only if its status is Done. Re-run this script after every new
result file, then check the changes in the markdown file.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PENDING = "Pending"


def load(path):
    """JSON file -> object, or None if the file is missing or broken."""
    try:
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def dig(data, *keys):
    """data[k1][k2]... or None if any key is missing."""
    for key in keys:
        try:
            data = data[key]
        except (KeyError, IndexError, TypeError):
            return None
    return data


def num(value, digits=3):
    if value is None:
        return None
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return f"{value:,}" if isinstance(value, int) else str(value)


def share(part, whole):
    return None if not whole or part is None else f"{100 * part / whole:.1f}%"


def draft_counts(path):
    """Category counts of a hand-labelled CSV, largest first, or None if the file is missing."""
    try:
        with open(ROOT / path, encoding="utf-8") as f:
            counts = Counter(row["category"].strip() or "(empty)" for row in csv.DictReader(f))
    except (OSError, KeyError):
        return None
    return ", ".join(f"{name} {n}" for name, n in counts.most_common())


def build_facts():
    """The list of facts: (group, fact, source file, function that returns the value or None)."""
    facts = []

    def add(group, fact, source, getter):
        facts.append((group, fact, source, getter))

    # ---- Data ----
    clean, cve, attack = "data/processed/stats_clean.json", "data/processed/stats_cve.json", "data/processed/stats_attack.json"
    add("Data", "CVEs read from the raw NVD files (2022 to 2025)", clean, lambda: num(dig(load(clean), "cleaning_funnel", "read")))
    add("Data", "Clean CVE records (after all filters)", clean, lambda: num(dig(load(clean), "cleaning_funnel", "description_long_enough")))
    add("Data", "CVE records after exact and near-duplicate removal", cve, lambda: num(dig(load(cve), "steps", "2_near_dedup", "count")))
    for key, name in (("5_final_train", "train"), ("5_final_val", "validation"), ("5_final_test", "natural test"), ("5_final_test_balanced", "balanced test")):
        add("Data", f"Severity examples, {name} file", cve, lambda key=key: num(dig(load(cve), "steps", key, "count")))
    for key, name in (("5_final_train", "final train"), ("5_final_test", "natural test")):
        add("Data", f"CNA share of the {name} file (computed from the label-source counts)", cve,
            lambda key=key: share(dig(load(cve), "steps", key, "cvss_source", "cna"), dig(load(cve), "steps", key, "count")))
    add("Data", "ATT&CK usable examples", attack, lambda: num(dig(load(attack), "after_dedup")))
    for split in ("train", "val", "test"):
        add("Data", f"ATT&CK examples, {split} split", attack, lambda split=split: num(dig(load(attack), "splits", split, "examples")))

    # ---- Baselines ----
    tfidf, major = "results/baseline_tfidf.json", "results/baseline_majority.json"
    for test_file, label in (("severity_test.jsonl", "natural test"), ("severity_test_balanced.jsonl", "balanced test")):
        for part, part_label in (("all", "all labels"), ("nvd", "NVD labels"), ("cna", "CNA labels")):
            add("Baselines", f"TF-IDF + logistic regression, macro-F1, {label}, {part_label}", tfidf,
                lambda t=test_file, p=part: num(dig(load(tfidf), "tests", t, p, "macro_f1")))
        add("Baselines", f"TF-IDF + logistic regression, accuracy, {label}", tfidf,
            lambda t=test_file: num(dig(load(tfidf), "tests", t, "all", "accuracy")))
        add("Baselines", f"Always-MEDIUM baseline, macro-F1, {label}", major,
            lambda t=test_file: num(dig(load(major), "baselines", "always_medium", "tests", t, "all", "macro_f1")))

    # ---- Training ----
    # The values come from the summary file, which was written from the text log of the first run,
    # because results/train_qlora_05b.json was overwritten by a resume of a finished run.
    train = "results/train_qlora_05b_summary.json"
    add("Training", "Main run: mean training loss (value from the text log)", train, lambda: num(dig(load(train), "mean_train_loss"), 4))
    add("Training", "Main run: training time in seconds (value from the text log)", train, lambda: num(dig(load(train), "train_runtime_seconds")))
    add("Training", "Main run: optimizer steps (the plan said 750; cause of the difference unconfirmed)", train, lambda: num(dig(load(train), "optimizer_steps")))
    add("Training", "Main run: examples (severity + ATT&CK)", train,
        lambda: None if dig(load(train), "examples") is None else f"{dig(load(train), 'examples', 'severity'):,} + {dig(load(train), 'examples', 'attack'):,}")
    add("Training", "Main run: examples longer than 512 tokens", train,
        lambda: None if dig(load(train), "examples_longer_than_max_length_512") is None else
        f"{dig(load(train), 'examples_longer_than_max_length_512', 'count')} of {dig(load(train), 'examples_longer_than_max_length_512', 'of'):,}")

    # ---- Model evaluation ----
    for run, run_label in (("zeroshot_05b", "zero-shot base"), ("fewshot_05b", "few-shot base"), ("finetuned_05b", "fine-tuned")):
        path = f"results/{run}.json"
        for test_file, label in (("severity_test", "natural test"), ("severity_test_balanced", "balanced test")):
            for part, part_label in (("all", "all labels"), ("nvd", "NVD labels"), ("cna", "CNA labels")):
                if test_file == "severity_test_balanced" and part != "all":
                    continue
                add("Model evaluation", f"{run_label}: severity macro-F1, {label}, {part_label}", path,
                    lambda p=path, t=test_file, g=part: num(dig(load(p), "severity_tests", t, "by_source", g, "macro_f1")))
        add("Model evaluation", f"{run_label}: severity accuracy, natural test, all labels", path,
            lambda p=path: num(dig(load(p), "severity_tests", "severity_test", "by_source", "all", "accuracy")))
        add("Model evaluation", f"{run_label}: ATT&CK exact-match accuracy", path, lambda p=path: num(dig(load(p), "attack", "exact_match_accuracy")))
        add("Model evaluation", f"{run_label}: ATT&CK parent-technique accuracy", path, lambda p=path: num(dig(load(p), "attack", "parent_accuracy")))
        add("Model evaluation", f"{run_label}: ATT&CK unparseable outputs (of 1,642)", path, lambda p=path: num(dig(load(p), "attack", "unparseable")))
        add("Model evaluation", f"{run_label}: ATT&CK predicted ids not in our data", path, lambda p=path: num(dig(load(p), "attack", "ids_not_in_our_data")))
        add("Model evaluation", f"{run_label}: made-up CVE ids answered with a severity", path,
            lambda p=path: None if dig(load(p), "hallucination", "gave_a_severity") is None else
            f"{dig(load(p), 'hallucination', 'gave_a_severity')} of {dig(load(p), 'hallucination', 'n')}")

    # ---- NVD minus CNA gap (computed here from two numbers of the same file) ----
    def gap(data, nvd_keys, cna_keys):
        a, b = dig(data, *nvd_keys), dig(data, *cna_keys)
        return None if a is None or b is None else num(a - b)

    for test_file, label in (("severity_test", "natural test"), ("severity_test_balanced", "balanced test")):
        path = "results/finetuned_05b.json"
        add("Model evaluation", f"Fine-tuned: macro-F1 on NVD labels minus CNA labels, {label} (computed)", path,
            lambda t=test_file, p=path: gap(load(p), ("severity_tests", t, "by_source", "nvd", "macro_f1"), ("severity_tests", t, "by_source", "cna", "macro_f1")))
        add("Baselines", f"TF-IDF: macro-F1 on NVD labels minus CNA labels, {label} (computed)", tfidf,
            lambda t=test_file: gap(load(tfidf), ("tests", t + ".jsonl", "nvd", "macro_f1"), ("tests", t + ".jsonl", "cna", "macro_f1")))

    # ---- Tier 1 ----
    sig = "results/significance_finetuned_vs_tfidf.json"
    for test_file, label in (("severity_test", "natural test"), ("severity_test_balanced", "balanced test")):
        for group, glabel in (("all", "all labels"), ("nvd", "NVD labels"), ("cna", "CNA labels")):
            add("Tier 1", f"Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], {label}, {glabel}", sig,
                lambda t=test_file, g=group: None if dig(load(sig), "tests", t, "groups", g, "macro_f1") is None else
                "{:.3f} [{:.3f}, {:.3f}]".format(dig(load(sig), "tests", t, "groups", g, "macro_f1", "diff_a_minus_b"),
                                               *dig(load(sig), "tests", t, "groups", g, "macro_f1", "diff_ci95")))
            add("Tier 1", f"McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), {label}, {glabel}", sig,
                lambda t=test_file, g=group: None if dig(load(sig), "tests", t, "groups", g, "mcnemar_accuracy") is None else
                "{:.2g} ({} / {})".format(dig(load(sig), "tests", t, "groups", g, "mcnemar_accuracy", "p_value"),
                                         dig(load(sig), "tests", t, "groups", g, "mcnemar_accuracy", "a_right_b_wrong"),
                                         dig(load(sig), "tests", t, "groups", g, "mcnemar_accuracy", "a_wrong_b_right")))
    merge = "results/merge_check.json"
    add("Tier 1", "Adapter folder on disk, all files (MB; contents not checked)", merge,
        lambda: num(None if dig(load(merge), "adapter_folder_bytes") is None else dig(load(merge), "adapter_folder_bytes") / 1e6, 1))
    add("Tier 1", "Trainable parameters, percent of base + adapter (merge check)", merge, lambda: num(dig(load(merge), "trainable_percent"), 2))
    add("Tier 1", "Merged against adapter-only: identical labels", merge,
        lambda: None if dig(load(merge), "identical_labels") is None else f"{dig(load(merge), 'identical_labels')} of {dig(load(merge), 'n')}")
    add("Tier 1", "Merged against adapter-only: accuracy (adapter / merged)", merge,
        lambda: None if dig(load(merge), "accuracy_adapter") is None else f"{dig(load(merge), 'accuracy_adapter'):.3f} / {dig(load(merge), 'accuracy_merged'):.3f}")
    prec = "results/precision_compare.json"
    for i, label in ((0, "4-bit"), (1, "fp16")):
        add("Tier 1", f"{label} inference, 300 examples: accuracy / macro-F1 / peak GPU memory MB / tokens per second", prec,
            lambda i=i: None if dig(load(prec), "runs", i, "macro_f1") is None else
            f"{dig(load(prec), 'runs', i, 'accuracy'):.3f} / {dig(load(prec), 'runs', i, 'macro_f1'):.3f} / {dig(load(prec), 'runs', i, 'peak_gpu_memory_mb'):.0f} / {dig(load(prec), 'runs', i, 'tokens_per_second_approx'):.1f}")
    add("Tier 1", "4-bit and fp16: identical outputs", prec,
        lambda: None if dig(load(prec), "identical_outputs_between_precisions") is None else f"{dig(load(prec), 'identical_outputs_between_precisions')} of 300")
    forget = "results/forgetting_arc_easy.json"
    add("Tier 1", "ARC-Easy accuracy (300 questions): base model", forget, lambda: num(dig(load(forget), "base", "accuracy")))
    add("Tier 1", "ARC-Easy accuracy (300 questions): fine-tuned model", forget, lambda: num(dig(load(forget), "finetuned", "accuracy")))
    add("Tier 1", "ARC-Easy McNemar exact p value", forget, lambda: num(dig(load(forget), "mcnemar_exact", "p_value"), 3))
    cal = "results/calibration_finetuned_05b.json"
    for test_file, label in (("severity_test", "natural test"), ("severity_test_balanced", "balanced test")):
        add("Tier 1", f"Expected calibration error (10 bins), {label}", cal, lambda t=test_file: num(dig(load(cal), "tests", t, "ece")))
        add("Tier 1", f"Mean confidence / accuracy of the readable answers, {label}", cal,
            lambda t=test_file: None if dig(load(cal), "tests", t, "ece") is None else
            f"{dig(load(cal), 'tests', t, 'mean_confidence'):.3f} / {dig(load(cal), 'tests', t, 'accuracy_on_used'):.3f}")
    draft = "results/error_analysis_finetuned_05b_severity_test_draft.csv"
    add("Tier 1", "Error analysis, 30 sampled mistakes: DRAFT category counts, not reviewed by the author", draft,
        lambda: draft_counts(draft))

    # ---- Tier 2 ----
    # Every run of the plan gets the same rows, so a new result file is picked up without edits.
    for name in ablation_names():
        path, train_log = f"results/{name}.json", f"results/ablations/train_{name}.json"

        def macro(p, test_file, groups):
            if dig(load(p), "severity_tests", test_file, "by_source", "all", "macro_f1") is None:
                return None
            return " / ".join(num(dig(load(p), "severity_tests", test_file, "by_source", g, "macro_f1")) for g in groups)

        add("Tier 2", f"Ablation {name} (1 epoch): severity macro-F1, natural test (all / NVD / CNA)", path,
            lambda p=path: macro(p, "severity_test", ("all", "nvd", "cna")))
        add("Tier 2", f"Ablation {name} (1 epoch): severity macro-F1, balanced test (all / NVD / CNA)", path,
            lambda p=path: macro(p, "severity_test_balanced", ("all", "nvd", "cna")))
        add("Tier 2", f"Ablation {name} (1 epoch): ATT&CK exact / parent", path,
            lambda p=path: None if dig(load(p), "attack", "exact_match_accuracy") is None else
            f"{dig(load(p), 'attack', 'exact_match_accuracy'):.3f} / {dig(load(p), 'attack', 'parent_accuracy'):.3f}")
        add("Tier 2", f"Ablation {name} (1 epoch): training time in seconds / mean training loss / optimizer steps", train_log,
            lambda t=train_log: None if dig(load(t), "train_runtime_seconds") is None else
            f"{dig(load(t), 'train_runtime_seconds'):.0f} / {dig(load(t), 'final_train_loss'):.4f} / "
            f"{steps_of(load(t))}")

    # Optional run, outside the plan (see docs/stage-08-ablations/README.md). Same rows, labelled as optional.
    opt = "results/abl_natural_mix.json"

    def opt_macro(test_file):
        if dig(load(opt), "severity_tests", test_file, "by_source", "all", "macro_f1") is None:
            return None
        return " / ".join(num(dig(load(opt), "severity_tests", test_file, "by_source", g, "macro_f1"))
                          for g in ("all", "nvd", "cna"))

    add("Tier 2 (optional, not in the plan)", "abl_natural_mix (1 epoch): severity macro-F1, natural test (all / NVD / CNA)",
        opt, lambda: opt_macro("severity_test"))
    add("Tier 2 (optional, not in the plan)", "abl_natural_mix (1 epoch): severity macro-F1, balanced test (all / NVD / CNA)",
        opt, lambda: opt_macro("severity_test_balanced"))
    add("Tier 2 (optional, not in the plan)", "abl_natural_mix (1 epoch): ATT&CK exact / parent", opt,
        lambda: None if dig(load(opt), "attack", "exact_match_accuracy") is None else
        f"{dig(load(opt), 'attack', 'exact_match_accuracy'):.3f} / {dig(load(opt), 'attack', 'parent_accuracy'):.3f}")
    opt_train = "results/ablations/train_abl_natural_mix.json"
    add("Tier 2 (optional, not in the plan)",
        "abl_natural_mix (1 epoch): training time in seconds / mean training loss / optimizer steps", opt_train,
        lambda: None if dig(load(opt_train), "train_runtime_seconds") is None else
        f"{dig(load(opt_train), 'train_runtime_seconds'):.0f} / {dig(load(opt_train), 'final_train_loss'):.4f} / "
        f"{steps_of(load(opt_train))}")

    # Optional seed check, outside the plan: abl_r16_n1000 with two more training seeds (seed 42 is in the plan).
    for seed in (43, 44):
        sp = f"results/abl_r16_n1000_seed{seed}.json"

        def seed_macro(p=sp):
            if dig(load(p), "severity_tests", "severity_test", "by_source", "all", "macro_f1") is None:
                return None
            return " / ".join(num(dig(load(p), "severity_tests", "severity_test", "by_source", g, "macro_f1"))
                              for g in ("all", "nvd", "cna"))

        add("Seed check (optional, not in the plan)",
            f"abl_r16_n1000, training seed {seed}: severity macro-F1, natural test (all / NVD / CNA)", sp, seed_macro)
        add("Seed check (optional, not in the plan)",
            f"abl_r16_n1000, training seed {seed}: severity macro-F1, balanced test (all)", sp,
            lambda p=sp: None if dig(load(p), "severity_tests", "severity_test_balanced", "by_source", "all", "macro_f1") is None
            else num(dig(load(p), "severity_tests", "severity_test_balanced", "by_source", "all", "macro_f1")))
        add("Seed check (optional, not in the plan)",
            f"abl_r16_n1000, training seed {seed}: ATT&CK exact / parent", sp,
            lambda p=sp: None if dig(load(p), "attack", "exact_match_accuracy") is None else
            f"{dig(load(p), 'attack', 'exact_match_accuracy'):.3f} / {dig(load(p), 'attack', 'parent_accuracy'):.3f}")
        st = f"results/ablations/train_abl_r16_n1000_seed{seed}.json"
        add("Seed check (optional, not in the plan)",
            f"abl_r16_n1000, training seed {seed}: training time in seconds / mean training loss / optimizer steps", st,
            lambda t=st: None if dig(load(t), "train_runtime_seconds") is None else
            f"{dig(load(t), 'train_runtime_seconds'):.0f} / {dig(load(t), 'final_train_loss'):.4f} / {steps_of(load(t))}")

    # Post-hoc correction, outside the main results. Pending until src/posthoc_correction.py has been run.
    ph = "results/posthoc_correction.json"

    def ph_cell(test_file, variant, metric):
        v = dig(load(ph), "tests", test_file, "variants", variant, metric, "value")
        return None if v is None else f"{v:.3f}"

    for test_file, label in (("severity_test", "natural test"), ("severity_test_balanced", "balanced test")):
        for metric, mname in (("macro_f1", "macro-F1"), ("ece", "ECE")):
            add("Post-hoc (not main results)",
                f"Post-hoc correction fitted on validation: {mname} on the {label}, stored answers / corrected", ph,
                lambda tf=test_file, m=metric: None if ph_cell(tf, "stored", m) is None else
                f"{ph_cell(tf, 'stored', m)} / {ph_cell(tf, 'temperature_and_prior_shift', m)}")
    return facts


def steps_of(train_json):
    """Optimizer steps: the field of a summary file, or the last step of a full training log."""
    steps = dig(train_json, "optimizer_steps")
    return steps if steps is not None else dig(train_json, "log_history", -1, "step")


def ablation_names(plan="configs/ablations/plan.yaml"):
    """Run names in the order of the plan file. Falls back to the fixed list if the file cannot be read."""
    try:
        import yaml
        return [r["name"] for r in yaml.safe_load((ROOT / plan).read_text(encoding="utf-8"))["runs"]]
    except Exception:
        return ["abl_r8_n4000", "abl_r16_n4000", "abl_r32_n4000", "abl_r16_n2000", "abl_r16_n1000", "abl_cna16", "abl_cna50"]


def build_rows():
    rows = []
    for group, fact, source, getter in build_facts():
        value = getter()
        exists = (ROOT / source).exists()
        rows.append((group, fact, value if value is not None else PENDING, source if exists else f"{source} (file not found)",
                     "Planned" if value is None else "Draft" if "DRAFT" in fact else "Done"))
    return rows


def to_markdown(rows):
    done = sum(r[4] == "Done" for r in rows)
    lines = [
        "# Results ledger", "",
        "Every reported number of the project, with the file it comes from. This file is generated:",
        "`python src/collect_results.py --write docs/results-ledger.md`. Do not edit it by hand.", "",
        "- **Done**: the source file exists and holds the value.",
        "- **Planned**: the file does not exist yet. The value is Pending and must not be reported as a result.",
        "- **Draft**: the value exists but is a draft that the author must still review.",
        "- A smoke test or a `--max_steps` test (files in `results/smoke/`) is never a source here.",
        "- Tier 2 rows: every ablation has 1 epoch and one seed (42), so a small difference between two runs may be noise. "
        "What each ablation tests: see [stage 08](stage-08-ablations/README.md#results-and-metrics).", "",
        f"{done} of {len(rows)} facts are Done.", "",
        "| Group | Fact | Value | Source file | Status |", "|---|---|---|---|---|",
    ]
    lines += [f"| {g} | {f} | {v} | `{s}` | {st} |" for g, f, v, s, st in rows]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", help="also write the table as markdown to this file")
    args = parser.parse_args()
    rows = build_rows()
    width = max(len(r[1]) for r in rows)
    print(f"{'Group':<17}{'Fact':<{width + 2}}{'Value':<22}Status   Source")
    for g, f, v, s, st in rows:
        print(f"{g:<17}{f:<{width + 2}}{str(v):<22}{st:<9}{s}")
    if args.write:
        (ROOT / args.write).write_text(to_markdown(rows), encoding="utf-8")
        print(f"\nWrote {args.write}")


if __name__ == "__main__":
    main()
