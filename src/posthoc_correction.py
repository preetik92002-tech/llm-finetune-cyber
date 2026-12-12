"""POST-HOC correction of the severity answers. Not part of the main results.

Idea: the model was trained on a class-balanced set, and the natural test file has a different
class mix. This script asks whether a small correction, fitted on the VALIDATION file only,
changes the test scores. It does not change the model, and it is kept apart from the main results.

What it does:
  1. Reads the label probabilities (the four numbers per answer that evaluate.py saves with
     --save-label-probs) for the VALIDATION file and for the natural and balanced TEST files.
  2. Fits on the validation file only, by minimising the log loss (negative log-likelihood):
       - a temperature T (one number, divides the log-probabilities), and
       - one prior-shift weight per class (MEDIUM is the reference with weight 1).
     Corrected probability of class c is proportional to  weight_c * p_c ** (1 / T).
  3. Applies the fitted numbers UNCHANGED to the natural and the balanced test file.
  4. Reports accuracy, macro-F1 and ECE (expected calibration error, 10 bins, as in
     src/calibration.py) before and after, with 95% bootstrap intervals (resampling test
     examples with replacement; the fitted numbers are not refitted).

Four rows are reported, so the effect of each step can be seen:
  stored                    the answers saved by evaluate.py (the "before" of the main results)
  raw_argmax                the label with the highest raw probability (no correction)
  temperature_only          only T is fitted. It cannot change an answer, only the confidence
  temperature_and_prior_shift   the full correction
"stored" and "raw_argmax" can differ a little, because the saved answer is generated text and
the probability is read from the first token of the label.

Limits:
  - One seed, one validation file (natural class mix, 1,000 examples). There is no balanced
    validation file. The fitted weights therefore follow the natural class mix, and are
    expected to help the natural test file and to hurt the balanced one.
  - Test examples must not appear in the validation file. The script stops if an id is in both.
  - The bootstrap interval covers the test sample only, not the fit on the validation file.

Input files (made with src/evaluate.py --severity-test ... --save-label-probs, see
docs/stage-10-extensions/README.md for the Colab command of the validation file):
  results/finetuned_05b_val_probs_predictions.jsonl     validation (test_file "severity_val")
  results/finetuned_05b_probs_predictions.jsonl         natural and balanced test files

Usage:
    python src/posthoc_correction.py
    python src/posthoc_correction.py --selftest        checks the code on made-up numbers, writes nothing
Output: results/posthoc_correction.json
"""

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize, minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration import calibration  # noqa: E402
from significance import LABELS, accuracy, interval, macro_f1  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = LABELS.index("MEDIUM")  # weight fixed to 1
EPS = 1e-12
VARIANTS = ["stored", "raw_argmax", "temperature_only", "temperature_and_prior_shift"]


# ------------------------------------------------------------------ reading
def read_rows(path, test_file):
    rows = []
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r.get("task", "severity") == "severity" and r.get("test_file") == test_file:
            rows.append(r)
    if not rows:
        raise SystemExit(f"No severity rows for '{test_file}' in {path}.")
    for r in rows:
        if not r.get("label_probs"):
            raise SystemExit(f"'{test_file}' in {path} has no label_probs. Run evaluate.py with --save-label-probs.")
        if r.get("gold") not in LABELS:
            raise SystemExit(f"'{test_file}' in {path}: gold label '{r.get('gold')}' is not one of {LABELS}.")
    return rows


def prob_matrix(rows):
    p = np.array([[max(float(r["label_probs"][label]), EPS) for label in LABELS] for r in rows])
    return p / p.sum(axis=1, keepdims=True)


def gold_index(rows):
    return np.array([LABELS.index(r["gold"]) for r in rows])


# ------------------------------------------------------------------ the correction
def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def correct(p, temperature, bias):
    """q_c is proportional to exp(bias_c) * p_c ** (1 / T)."""
    return softmax(np.log(p) / temperature + bias)


def log_loss(p, y, temperature, bias):
    q = correct(p, temperature, bias)
    return float(-np.mean(np.log(np.maximum(q[np.arange(len(y)), y], EPS))))


def fit(p, y):
    """Fit on validation probabilities only. Returns T, the weights and the temperature-only T."""
    free = [i for i in range(len(LABELS)) if i != REFERENCE]

    def unpack(theta):
        bias = np.zeros(len(LABELS))
        bias[free] = theta[1:]
        return float(np.exp(theta[0])), bias

    def loss(theta):
        t, b = unpack(theta)
        return log_loss(p, y, t, b)

    res = minimize(loss, np.zeros(1 + len(free)), method="L-BFGS-B", bounds=[(-3, 3)] + [(-5, 5)] * len(free))
    t_full, bias = unpack(res.x)
    one = minimize_scalar(lambda lt: log_loss(p, y, float(np.exp(lt)), np.zeros(len(LABELS))),
                          bounds=(-3, 3), method="bounded")
    return {"temperature": t_full, "bias": bias, "temperature_only": float(np.exp(one.x)),
            "converged": bool(res.success), "optimizer_message": str(res.message)}


# ------------------------------------------------------------------ scoring
def variant_answers(rows, p, fitted):
    """For each variant: list of answers (None = no readable answer) and list of confidences (None = not usable)."""
    out = {}
    stored_pred, stored_conf = [], []
    for r in rows:
        ok = r.get("pred") in LABELS
        stored_pred.append(r["pred"] if ok else None)
        stored_conf.append(float(r["label_probs"][r["pred"]]) if ok and r["pred"] in r["label_probs"] else None)
    out["stored"] = (stored_pred, stored_conf)
    z = np.zeros(len(LABELS))
    for name, t, b in (("raw_argmax", 1.0, z), ("temperature_only", fitted["temperature_only"], z),
                       ("temperature_and_prior_shift", fitted["temperature"], fitted["bias"])):
        q = correct(p, t, b)
        if name == "temperature_only":  # the answer is the raw argmax; only the confidence changes
            answers = [LABELS[i] for i in np.argmax(p, axis=1)]
        else:
            answers = [LABELS[i] for i in np.argmax(q, axis=1)]
        out[name] = (answers, [float(c) for c in q.max(axis=1)] if name != "temperature_only"
                     else [float(q[i, np.argmax(p[i])]) for i in range(len(rows))])
    return out


def score(gold, answers, confs, idx):
    g = [gold[i] for i in idx]
    a = [answers[i] for i in idx]
    used = [(confs[i], answers[i] == gold[i]) for i in idx if confs[i] is not None and answers[i] is not None]
    ece = calibration([c for c, _ in used], [ok for _, ok in used])[0] if used else None
    return {"accuracy": accuracy(g, a), "macro_f1": macro_f1(g, a), "ece": ece}


def analyse_test(rows, fitted, resamples, seed):
    p = prob_matrix(rows)
    gold = [r["gold"] for r in rows]
    answers = variant_answers(rows, p, fitted)
    n = len(rows)
    everything = list(range(n))
    point = {v: score(gold, *answers[v], everything) for v in VARIANTS}
    rng = random.Random(seed)
    boots = {v: {m: [] for m in ("accuracy", "macro_f1", "ece")} for v in VARIANTS}
    diffs = {v: {m: [] for m in ("accuracy", "macro_f1", "ece")} for v in VARIANTS if v != "stored"}
    for _ in range(resamples):
        idx = [rng.randrange(n) for _ in range(n)]
        s = {v: score(gold, *answers[v], idx) for v in VARIANTS}
        for v in VARIANTS:
            for m in boots[v]:
                if s[v][m] is not None:
                    boots[v][m].append(s[v][m])
                if v != "stored" and s[v][m] is not None and s["stored"][m] is not None:
                    diffs[v][m].append(s[v][m] - s["stored"][m])

    def pack(value, values):
        return {"value": value, "ci95": interval(values) if values else None}

    result = {"n": n, "answers_not_readable_in_stored": sum(a is None for a in answers["stored"][0]),
              "variants": {v: {m: pack(point[v][m], boots[v][m]) for m in boots[v]} for v in VARIANTS},
              "difference_to_stored": {v: {m: pack(None if point[v][m] is None or point["stored"][m] is None
                                                   else point[v][m] - point["stored"][m], diffs[v][m])
                                           for m in diffs[v]} for v in diffs}}
    return result


def run(val_rows, test_sets, resamples, seed):
    pv, yv = prob_matrix(val_rows), gold_index(val_rows)
    fitted = fit(pv, yv)
    weights = {LABELS[i]: float(np.exp(fitted["bias"][i])) for i in range(len(LABELS))}
    z = np.zeros(len(LABELS))
    val_answers = variant_answers(val_rows, pv, fitted)
    vg = [r["gold"] for r in val_rows]
    out = {
        "status": "POST-HOC analysis. Not part of the main results. Fitted on validation only.",
        "seed": seed, "resamples": resamples, "labels": LABELS, "reference_class_weight_is_1": LABELS[REFERENCE],
        "fit": {
            "n_validation": len(val_rows),
            "validation_class_counts": {l: int(sum(g == l for g in vg)) for l in LABELS},
            "temperature": fitted["temperature"], "prior_shift_weights": weights,
            "temperature_only_T": fitted["temperature_only"],
            "converged": fitted["converged"], "optimizer_message": fitted["optimizer_message"],
            "validation_log_loss_before": log_loss(pv, yv, 1.0, z),
            "validation_log_loss_after": log_loss(pv, yv, fitted["temperature"], fitted["bias"]),
            "validation_note": "These two numbers and the validation scores below are IN-SAMPLE (the fit used them). They are not evidence.",
            "validation_in_sample": {v: score(vg, *val_answers[v], list(range(len(val_rows)))) for v in VARIANTS},
        },
        "tests": {},
    }
    for name, rows in test_sets.items():
        out["tests"][name] = analyse_test(rows, fitted, resamples, seed)
    return out


def print_report(out):
    f = out["fit"]
    print(f"Fitted on {f['n_validation']} validation examples: T = {f['temperature']:.3f}, "
          f"weights {{{', '.join(f'{k}: {v:.3f}' for k, v in f['prior_shift_weights'].items())}}}")
    for name, t in out["tests"].items():
        print(f"\n{name} (n = {t['n']}, {t['answers_not_readable_in_stored']} stored answers not readable)")
        print(f"  {'variant':30s} {'accuracy':>22s} {'macro-F1':>22s} {'ECE':>22s}")
        for v in VARIANTS:
            cells = []
            for m in ("accuracy", "macro_f1", "ece"):
                c = t["variants"][v][m]
                cells.append("n/a" if c["value"] is None else f"{c['value']:.3f} [{c['ci95'][0]:.3f}, {c['ci95'][1]:.3f}]")
            print(f"  {v:30s} {cells[0]:>22s} {cells[1]:>22s} {cells[2]:>22s}")


# ------------------------------------------------------------------ self test
def selftest():
    """Made-up numbers: the model is trained for equal classes, the data has a natural class mix."""
    rng = np.random.default_rng(0)
    prior = np.array([0.13, 0.34, 0.51, 0.02])

    def make(n, class_probs, tag):
        y = rng.choice(4, size=n, p=class_probs)
        signal = rng.normal(0, 1, (n, 4)) + 1.2 * np.eye(4)[y]
        p = softmax(signal * 1.5)  # a model that is a little overconfident, with no knowledge of the class mix
        rows = [{"id": f"{tag}{i}", "gold": LABELS[y[i]], "pred": LABELS[int(np.argmax(p[i]))],
                 "label_probs": {l: float(p[i, k]) for k, l in enumerate(LABELS)}} for i in range(n)]
        return rows

    val, nat = make(2000, prior, "v"), make(1000, prior, "n")
    out = run(val, {"natural": nat}, resamples=50, seed=1)
    f = out["fit"]
    assert f["converged"]
    assert f["validation_log_loss_after"] <= f["validation_log_loss_before"] + 1e-9, "the fit made the loss worse"
    assert abs(f["prior_shift_weights"]["MEDIUM"] - 1.0) < 1e-12
    print_report(out)
    print("\nself test passed (made-up numbers; nothing was written)")


# ------------------------------------------------------------------ main
def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--val-predictions", default=str(ROOT / "results" / "finetuned_05b_val_probs_predictions.jsonl"))
    parser.add_argument("--val-name", default="severity_val", help="test_file value of the validation rows")
    parser.add_argument("--test-predictions", default=str(ROOT / "results" / "finetuned_05b_probs_predictions.jsonl"))
    parser.add_argument("--test-names", nargs="+", default=["severity_test", "severity_test_balanced"])
    parser.add_argument("--resamples", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=str(ROOT / "results" / "posthoc_correction.json"))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        selftest()
        return

    for path in (args.val_predictions, args.test_predictions):
        if not Path(path).exists():
            raise SystemExit(f"{path} not found. See the header of this script for how to make it.")
    val_rows = read_rows(args.val_predictions, args.val_name)
    test_sets = {name: read_rows(args.test_predictions, name) for name in args.test_names}

    val_ids = {r.get("id") for r in val_rows if r.get("id")}
    if len(val_ids) != len(val_rows):
        raise SystemExit("The validation rows need a unique 'id' each (run evaluate.py with the current code).")
    for name, rows in test_sets.items():
        if len(rows) != len({r.get("id") for r in rows}) or not all(r.get("id") for r in rows):
            raise SystemExit(f"'{name}' needs a unique 'id' in every row.")
        shared = val_ids & {r["id"] for r in rows}
        if shared:
            raise SystemExit(f"{len(shared)} ids of '{name}' are also in the validation file. "
                             "The correction must be fitted on validation data that is not in the test file.")

    out = run(val_rows, test_sets, args.resamples, args.seed)
    out["inputs"] = {"validation": str(Path(args.val_predictions).name), "tests": str(Path(args.test_predictions).name)}
    print_report(out)
    Path(args.out).parent.mkdir(exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()
