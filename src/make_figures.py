"""Draw the charts used in the docs from the stats and results files.

Reads  data/processed/stats_clean.json, stats_cve.json, stats_attack.json
       results/train_*.json, results/*.json (evaluation runs)
Writes docs/images/*.png

A chart whose input file is missing, empty or all zeros is skipped with a
message. The script never invents numbers and never fails because of a missing file.

Usage:
    python src/make_figures.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no window
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
IMAGES = ROOT / "docs" / "images"

SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
COLORS = {"CRITICAL": "#b2182b", "HIGH": "#ef8a62", "MEDIUM": "#fddb7a", "LOW": "#67a9cf"}


def load(path):
    """Read a JSON file, or return None if it does not exist or is unreadable."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(fig, name):
    IMAGES.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(IMAGES / name, dpi=150)
    plt.close(fig)
    print(f"saved docs/images/{name}")


def label_bars(ax, bars, values):
    for b, v in zip(bars, values):
        ax.text(b.get_width(), b.get_y() + b.get_height() / 2, f" {v:,}", va="center", fontsize=8)


# ------------------------------------------------------------------ charts
def funnel_cves():
    """(1) How many CVEs are left after each cleaning and building step."""
    clean = load(PROCESSED / "stats_clean.json")
    build = load(PROCESSED / "stats_cve.json")
    steps = []  # (label, count)
    if clean:
        f = clean.get("cleaning_funnel", {})
        for key, label in [("read", "Read from raw files"), ("not_rejected", "Not rejected"),
                           ("has_cvss_v3_severity", "Has CVSS v3 severity"),
                           ("severity_not_none", "Severity is not NONE"),
                           ("description_long_enough", "Description long enough")]:
            if f.get(key):  # skip steps that are Pending (null)
                steps.append((label, f[key]))
    if build and build.get("steps", {}).get("0_loaded", {}).get("count"):
        for key, label in [("1_exact_dedup", "After exact dedup"), ("2_near_dedup", "After near-dedup")]:
            if build["steps"].get(key, {}).get("count"):
                steps.append((label, build["steps"][key]["count"]))
    if not steps:
        return print("skip: CVE funnel (no stats_clean.json)")
    fig, ax = plt.subplots(figsize=(8, 0.6 * len(steps) + 1.5))
    labels, values = zip(*steps)
    bars = ax.barh(labels[::-1], values[::-1], color="#4c78a8")
    label_bars(ax, bars, values[::-1])
    ax.set_xlim(0, max(values) * 1.15)
    ax.set_xlabel("CVE records")
    ax.set_title("CVE data funnel")
    save(fig, "cve_funnel.png")


def severity_per_split():
    """(2) Class counts per split. The first bar is all cleaned CVEs before dedup."""
    groups = {}  # name -> {class: count}
    clean = load(PROCESSED / "stats_clean.json")
    if clean and clean.get("severity_distribution"):
        groups["all cleaned\n(before dedup)"] = clean["severity_distribution"]
    build = load(PROCESSED / "stats_cve.json")
    if build:
        for key, name in [("5_final_train", "train"), ("5_final_val", "val"),
                          ("5_final_test", "test (natural)"), ("5_final_test_balanced", "test (balanced)")]:
            classes = build.get("steps", {}).get(key, {}).get("classes")
            if classes:
                groups[name] = classes
    if not groups:
        return print("skip: severity per split (no data)")
    fig, ax = plt.subplots(figsize=(1.6 * len(groups) + 3, 4.5))
    bottoms = [0] * len(groups)
    shares = []
    for g in groups.values():
        total = sum(g.get(s, 0) for s in SEVERITIES) or 1
        shares.append([100 * g.get(s, 0) / total for s in SEVERITIES])
    for i, sev in enumerate(SEVERITIES):  # stacked bars of percent per class
        vals = [s[i] for s in shares]
        ax.bar(list(groups), vals, bottom=bottoms, label=sev, color=COLORS[sev])
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylabel("Share of records (%)")
    ax.set_title("Severity class balance")
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    save(fig, "severity_per_split.png")


def source_per_split():
    """(3) Where the severity label came from (NVD or CNA), per split."""
    groups = {}
    clean = load(PROCESSED / "stats_clean.json")
    if clean and clean.get("cvss_source"):
        groups["all cleaned"] = clean["cvss_source"]
    build = load(PROCESSED / "stats_cve.json")
    if build:
        for key, name in [("5_final_train", "train"), ("5_final_val", "val"),
                          ("5_final_test", "test (natural)"), ("5_final_test_balanced", "test (balanced)")]:
            src = build.get("steps", {}).get(key, {}).get("cvss_source")
            if src:
                groups[name] = src
    if not groups:
        return print("skip: label source per split (no data)")
    fig, ax = plt.subplots(figsize=(1.6 * len(groups) + 3, 4.5))
    totals = [sum(g.values()) or 1 for g in groups.values()]
    bottoms = [0] * len(groups)
    for src, color in [("nvd", "#4c78a8"), ("cna", "#f58518")]:
        vals = [100 * g.get(src, 0) / t for g, t in zip(groups.values(), totals)]
        ax.bar(list(groups), vals, bottom=bottoms, label=src.upper(), color=color)
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylabel("Share of records (%)")
    ax.set_title("Label source: NVD vs CNA")
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    save(fig, "label_source_per_split.png")


def attack_splits():
    """(4) ATT&CK examples and source groups per split."""
    stats = load(PROCESSED / "stats_attack.json")
    if not stats or "splits" not in stats:
        return print("skip: ATT&CK splits (no stats_attack.json)")
    names = ["train", "val", "test"]
    examples = [stats["splits"][n]["examples"] for n in names]
    sources = [stats["splits"][n]["sources"] for n in names]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    for ax, vals, title in [(axes[0], examples, "Examples"), (axes[1], sources, "Groups / software (sources)")]:
        bars = ax.bar(names, vals, color="#54a24b")
        ax.set_title(title)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}", ha="center", va="bottom", fontsize=8)
    fig.suptitle("ATT&CK split sizes (a source is in one split only)")
    save(fig, "attack_splits.png")


def rolling_mean(values, window):
    """Moving average with a window that is shorter at the start. Simple and exact."""
    out, total = [], 0.0
    for i, v in enumerate(values):
        total += v
        if i >= window:
            total -= values[i - window]
        out.append(total / min(i + 1, window))
    return out


def training_loss():
    """(5) Training loss per step, from the log_history of results/train_*.json.

    The thin line is the loss of every logged step, the thick line a moving average over 20
    steps. Files without a log_history (the summary file) are skipped. Smoke tests are in
    results/smoke and are not drawn here.
    """
    files = sorted(RESULTS.glob("train_*.json"))
    fig, ax = plt.subplots(figsize=(7, 4))
    drawn = 0
    for f in files:
        data = load(f)
        points = [(h["step"], h["loss"]) for h in (data or {}).get("log_history", []) if "loss" in h]
        if points:
            steps, losses = zip(*points)
            name = f.stem.replace("train_", "")
            line, = ax.plot(steps, losses, alpha=0.25, linewidth=0.8)
            ax.plot(steps, rolling_mean(list(losses), 20), color=line.get_color(), linewidth=2, label=f"{name} (moving average of 20 steps)")
            drawn += 1
    if not drawn:
        plt.close(fig)
        return print("skip: training loss (no results/train_*.json with a log_history yet)")
    ax.set_xlabel("Optimizer step")
    ax.set_ylabel("Training loss")
    ax.set_title("Training loss")
    ax.legend()
    save(fig, "training_loss.png")


def severity_f1(entry, test_file, group="all"):
    """Macro-F1 from an evaluation result (evaluate.py) for one test file and label group."""
    try:
        return entry["severity_tests"][test_file]["by_source"][group]["macro_f1"]
    except (KeyError, TypeError):
        return None


def model_entries():
    """(label, severity getter) for baselines and models. Missing files give None and are skipped."""
    tfidf, major = load(RESULTS / "baseline_tfidf.json"), load(RESULTS / "baseline_majority.json")

    def from_tfidf(test_file, group):
        try:
            return tfidf["tests"][test_file + ".jsonl"][group]["macro_f1"]
        except (KeyError, TypeError):
            return None

    def from_major(test_file, group):
        try:
            return major["baselines"]["always_medium"]["tests"][test_file + ".jsonl"][group]["macro_f1"]
        except (KeyError, TypeError):
            return None

    entries = [("Always MEDIUM", from_major, major is not None), ("TF-IDF + logistic regression", from_tfidf, tfidf is not None)]
    for run, label in (("zeroshot_05b", "Zero-shot base"), ("fewshot_05b", "Few-shot base"), ("finetuned_05b", "Fine-tuned")):
        data = load(RESULTS / f"{run}.json")
        entries.append((label, lambda tf, g, d=data: severity_f1(d, tf, g), data is not None))
    return [(label, getter) for label, getter, ok in entries if ok]


def evaluation_scores():
    """(6) Model comparison: severity macro-F1 on both test files, and ATT&CK scores."""
    entries = model_entries()
    if len(entries) < 3:
        return print("skip: evaluation scores (no model evaluation results yet)")
    colors = ["#bbbbbb", "#888888", "#9ecae1", "#6baed6", "#08519c"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    for ax, (test_file, title) in zip(axes[:2], (("severity_test", "Severity macro-F1, natural test (n=1,000)"),
                                                 ("severity_test_balanced", "Severity macro-F1, balanced test (n=600)"))):
        labels = [l for l, _ in entries]
        values = [g(test_file, "all") for _, g in entries]
        bars = ax.bar(range(len(values)), [v or 0 for v in values], color=colors[-len(values):])
        for b, v in zip(bars, values):
            ax.text(b.get_x() + b.get_width() / 2, (v or 0) + 0.01, "n/a" if v is None else f"{v:.3f}", ha="center", fontsize=8)
        ax.set_xticks(range(len(labels)), labels, rotation=25, ha="right", fontsize=8)
        ax.set_ylim(0, 0.8)
        ax.set_title(title, fontsize=10)
    # ATT&CK: exact and parent match of the three models
    runs = [(r, l) for r, l in (("zeroshot_05b", "Zero-shot"), ("fewshot_05b", "Few-shot"), ("finetuned_05b", "Fine-tuned")) if load(RESULTS / f"{r}.json")]
    for i, (key, name) in enumerate((("exact_match_accuracy", "Exact match"), ("parent_accuracy", "Parent technique"))):
        vals = [((load(RESULTS / f"{r}.json") or {}).get("attack") or {}).get(key, 0) for r, _ in runs]
        bars = axes[2].bar([j + i * 0.38 for j in range(len(runs))], vals, width=0.38, label=name)
        for b, v in zip(bars, vals):
            axes[2].text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.3f}", ha="center", fontsize=8)
    axes[2].set_xticks([j + 0.19 for j in range(len(runs))], [l for _, l in runs])
    axes[2].set_ylim(0, 0.8)
    axes[2].set_title("ATT&CK technique naming (n=1,642)", fontsize=10)
    axes[2].legend(fontsize=8)
    axes[1].set_xlabel("One training run, one seed. Paired test against TF-IDF: see stage 07.", fontsize=8)
    save(fig, "evaluation_scores.png")


def evaluation_by_source():
    """(7) Severity macro-F1 on NVD-labelled and CNA-labelled test examples (natural test file)."""
    entries = model_entries()
    if len(entries) < 3:
        return print("skip: evaluation by source (no model evaluation results yet)")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [l for l, _ in entries]
    for i, (group, color) in enumerate((("nvd", "#4c78a8"), ("cna", "#f58518"))):
        vals = [g("severity_test", group) or 0 for _, g in entries]
        bars = ax.bar([j + i * 0.38 for j in range(len(labels))], vals, width=0.38, color=color, label=f"{group.upper()} labels")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.3f}", ha="center", fontsize=7)
    ax.set_xticks([j + 0.19 for j in range(len(labels))], labels, rotation=20, ha="right", fontsize=8)
    ax.set_ylim(0, 0.8)
    ax.set_ylabel("Macro-F1")
    ax.set_title("Natural test file: NVD labels (n=379) and CNA labels (n=621)", fontsize=10)
    ax.legend()
    save(fig, "evaluation_by_source.png")


if __name__ == "__main__":
    for chart in (funnel_cves, severity_per_split, source_per_split, attack_splits, training_loss, evaluation_scores, evaluation_by_source):
        try:
            chart()
        except Exception as exc:  # one broken chart must not stop the others
            print(f"skip: {chart.__name__} ({type(exc).__name__}: {exc})")
