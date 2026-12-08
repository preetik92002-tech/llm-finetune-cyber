"""Run the planned ablations (Tier 2) one by one, then build a table and a chart.

Plan: configs/ablations/plan.yaml. Every run has its own config, its own output folder and its own
result file (results/<run name>.json), so it can never overwrite the main run.

For each run this script
  1. trains with src/train.py (the config sets 1 epoch; the adapter goes to <output root>/<name>)
  2. evaluates the adapter with src/evaluate.py, with the same seed, batch size, output length
     and 4-bit setting as every other evaluation (see docs/evaluation-protocol.md)
Then it writes results/ablations.md (a table) and results/ablations.png (charts).

A run whose result file already exists is skipped, so an interrupted session can continue.
Use --resume to continue a training run from its newest checkpoint. Use --force to redo a run.

Examples:
    python src/run_ablations.py --dry-run                                  print the plan
    python src/run_ablations.py --output-root /content/drive/MyDrive/cyber-slm/ablations --only abl_r16_n4000
    python src/run_ablations.py --only-report                              rebuild table and chart

Needs a CUDA GPU for training and evaluation (use Colab).
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

# The evaluation settings are the same for every compared run. Keep them in one place.
EVAL_SETTINGS = ["--seed", "42", "--batch-size", "8", "--max-new-tokens", "32"]


def load_plan(path):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))["runs"]


def run_one(run, output_root, resume, force, eval_task):
    """Train and evaluate one run. Returns True on success."""
    name = run["name"]
    if (RESULTS / f"{name}.json").exists() and not force:
        print(f"[{name}] result file exists, skipping")
        return True
    config = yaml.safe_load((ROOT / run["config"]).read_text(encoding="utf-8"))
    adapter_dir = Path(output_root) / name
    py = sys.executable

    print(f"[{name}] training")
    train = [py, str(ROOT / "src" / "train.py"), "--config", run["config"], "--output_dir", str(adapter_dir)]
    if resume:
        train.append("--resume")
    if subprocess.run(train, cwd=ROOT).returncode != 0:
        print(f"[{name}] TRAINING FAILED")
        return False

    print(f"[{name}] evaluating")
    evaluate = [py, str(ROOT / "src" / "evaluate.py"), "--mode", "fine-tuned", "--model", config["model_name"],
                "--adapter", str(adapter_dir), "--name", name, "--hallucination-n", "0", "--task", eval_task] + EVAL_SETTINGS
    if subprocess.run(evaluate, cwd=ROOT).returncode != 0:
        print(f"[{name}] EVALUATION FAILED")
        return False
    return True


# ------------------------------------------------------------------ report
def load_result(name):
    path = RESULTS / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def f3(x):
    return "n/a" if x is None else f"{x:.3f}"


def group_value(result, test_file, group, key):
    """One number from the results JSON: severity_tests > <test file> > by_source > <group> > <key>."""
    try:
        return result["severity_tests"][test_file]["by_source"][group][key]
    except (KeyError, TypeError):
        return None


def write_table(runs, path):
    lines = ["# Ablation results", "",
             "Each run: 1 epoch, same seed and evaluation settings. `not run` means no result file exists.",
             "Macro-F1 is shown for all samples (all), NVD labels only and CNA labels only.", "",
             "| Run | Group | LoRA rank | Severity examples | CNA share in train | Natural test: all | NVD | CNA | Balanced test: all | ATT&CK exact |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for run in runs:
        r = load_result(run["name"])
        share = "main data (about 16%)" if run["cna_share"] is None else f"{run['cna_share']:.0%}"
        head = f"| {run['name']} | {run['group']} | {run['rank']} | {run['severity_examples']} | {share} |"
        if r is None:
            lines.append(head + " not run | | | | |")
            continue
        attack = (r.get("attack") or {}).get("exact_match_accuracy")
        lines.append(head + f" {f3(group_value(r, 'severity_test', 'all', 'macro_f1'))} | {f3(group_value(r, 'severity_test', 'nvd', 'macro_f1'))} |"
                     f" {f3(group_value(r, 'severity_test', 'cna', 'macro_f1'))} | {f3(group_value(r, 'severity_test_balanced', 'all', 'macro_f1'))} | {f3(attack)} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot(runs, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def value(name, group="all"):
        r = load_result(name)
        return group_value(r, "severity_test", group, "macro_f1") if r else None

    by_name = {r["name"]: r for r in runs}
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    # 1. data size, rank 16
    pts = sorted((by_name[n]["severity_examples"], value(n)) for n in by_name if by_name[n]["rank"] == 16 and by_name[n]["group"] in ("size",) or n == "abl_r16_n4000")
    pts = [(x, y) for x, y in pts if y is not None]
    if pts:
        axes[0].plot(*zip(*pts), marker="o")
    axes[0].set(title="Severity examples (rank 16)", xlabel="Severity training examples", ylabel="Macro-F1, natural test")
    # 2. rank, about 4,000 examples
    pts = sorted((by_name[n]["rank"], value(n)) for n in by_name if by_name[n]["group"] == "rank")
    pts = [(x, y) for x, y in pts if y is not None]
    if pts:
        axes[1].plot(*zip(*pts), marker="o")
        axes[1].set_xscale("log", base=2)
    axes[1].set(title="LoRA rank (about 4,000 examples)", xlabel="Rank", ylabel="Macro-F1, natural test")
    # 3. label source: NVD and CNA macro-F1 for the two training sets
    names = [n for n in ("abl_cna16", "abl_cna50") if load_result(n)]
    for i, group in enumerate(("nvd", "cna")):
        axes[2].bar([j + i * 0.38 for j in range(len(names))], [value(n, group) or 0 for n in names], width=0.38, label=f"{group.upper()} test labels")
    axes[2].set_xticks([j + 0.19 for j in range(len(names))], [f"{n.replace('abl_cna', '')}% CNA in train" for n in names])
    axes[2].set(title="Label source in training", ylabel="Macro-F1, natural test")
    if names:
        axes[2].legend()
    for ax in axes:
        ax.set_ylim(0, 1)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", default="configs/ablations/plan.yaml")
    parser.add_argument("--output-root", default="outputs/ablations", help="folder for the adapters, for example a Drive folder")
    parser.add_argument("--only", nargs="+", help="run only these run names")
    parser.add_argument("--task", default="both", choices=["severity", "attack", "both"], help="evaluation tasks (severity is faster)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only-report", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    runs = load_plan(args.plan)
    chosen = [r for r in runs if not args.only or r["name"] in args.only]
    if args.only and len(chosen) != len(args.only):
        raise SystemExit(f"Unknown run name in --only. Known names: {', '.join(r['name'] for r in runs)}")
    print(f"{len(chosen)} of {len(runs)} runs selected:")
    for r in chosen:
        print(f"  {r['name']:<16} {r['group']:<13} rank {r['rank']:<3} severity examples {r['severity_examples']:<5} planned steps {r['planned_steps']}")
    if args.dry_run:
        return

    failed = []
    if not args.only_report:
        for r in chosen:
            if not run_one(r, args.output_root, args.resume, args.force, args.task):
                failed.append(r["name"])  # keep going: one failure should not lose the others
    RESULTS.mkdir(exist_ok=True)
    if not any(load_result(r["name"]) for r in runs):
        print("No run has a result file yet, so no table or chart was written.")
    else:
        write_table(runs, RESULTS / "ablations.md")
        plot(runs, RESULTS / "ablations.png")
        print(f"Wrote {RESULTS / 'ablations.md'} and {RESULTS / 'ablations.png'}")
    if failed:
        print("Failed runs:", ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
