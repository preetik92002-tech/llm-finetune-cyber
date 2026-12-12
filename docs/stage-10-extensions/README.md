# Stage 10: Extensions

**Status:** In progress. Tier 1 is done except the manual sorting of the error sample. Tier 2: done for 7 of 7 runs, and the optional seed check is done. The post-hoc correction is Pending. Tier 3 is not planned.

## Goal

After the main pipeline works, extra experiments check the finished model more closely and test a few ideas.
They are planned in [docs/roadmap-advanced.md](../roadmap-advanced.md). This page is the stage summary.

## Concepts

- **Tier 1: checks of the finished model.** Confidence intervals and a paired test against TF-IDF, per-class F1 and an error analysis, merging the adapter, 4-bit against fp16 inference, a forgetting check on ARC-Easy, and calibration. See [glossary](../glossary.md) for the terms.
- **Tier 2: ablations.** LoRA rank, training-data size, and the share of CNA labels in training ([stage 08](../stage-08-ablations/README.md)).
- **Tier 3: preference tuning (DPO).** Recommended to skip: the task has one correct label per example, so there is no real preference signal. The reasons are in the roadmap.
- **Ideas not planned in detail:** predict the [CWE](../glossary.md#cwe) id of a CVE (the data holds CWE ids), use other ATT&CK matrices (only Enterprise is used now), try a larger base model.
- A result of an experiment is reported only after it has run and a result file exists ([results ledger](../results-ledger.md)).

## Flowchart

```mermaid
flowchart TD
    A["Main run and main evaluation (stages 06 and 07)"] --> B["Tier 1: checks of the finished model"]
    B --> C["Tier 2: ablations, if time allows"]
    C --> D["collect_results.py: facts with source files"]
    D --> E["Update docs, experiment log and journal"]
```

## What the code does

| Script | Experiment |
|---|---|
| [src/significance.py](../../src/significance.py) | Bootstrap 95% intervals, paired difference, McNemar test |
| [src/make_error_sample.py](../../src/make_error_sample.py) | 30 sampled mistakes for manual sorting ([template](../error-analysis-template.md)) |
| [src/merge_and_check.py](../../src/merge_and_check.py) | Merge the adapter, compare outputs, adapter size, trainable parameters |
| [src/compare_precision.py](../../src/compare_precision.py) | 4-bit against fp16: accuracy, GPU memory, tokens per second |
| [src/eval_forgetting.py](../../src/eval_forgetting.py) | ARC-Easy, 300 questions, base against fine-tuned |
| [src/calibration.py](../../src/calibration.py) | Expected calibration error and reliability chart (needs `evaluate.py --save-label-probs`) |
| [src/make_label_source_sets.py](../../src/make_label_source_sets.py), [src/run_ablations.py](../../src/run_ablations.py) | Label-source and other ablations |
| [src/collect_results.py](../../src/collect_results.py) | The table of facts and source files |

All of them run from `notebooks/colab_experiments.ipynb`.

## How to run

Open `notebooks/colab_experiments.ipynb` on Colab after the main run is finished. Each cell has a note with what it does, what success looks like and what to paste back. See the [run sheet](../run-sheet.md).

## Results and metrics

Tier 1 results are in [stage 07](../stage-07-evaluation/README.md#tier-1-checks-done-except-the-manual-error-sorting) and the first ablation in [stage 08](../stage-08-ablations/README.md#results-and-metrics). All numbers with their sources: [results ledger](../results-ledger.md). Run log: [experiment-log.md](../experiment-log.md).

![Three charts of natural-test macro-F1 for the ablation runs: by number of severity examples, by LoRA rank and by CNA share in training](../images/ablations.png)

Natural-test macro-F1, one seed per point: 0.285, 0.381 and 0.383 for 1,000, 2,000 and 4,000 severity examples; 0.381, 0.383 and 0.375 for rank 8, 16 and 32; with 16% and 50% CNA labels in training the NVD scores are 0.383 and 0.360 and the CNA scores 0.287 and 0.262. The seed check below shows a spread of 0.089 on one config, so small differences may be noise.

## Post-hoc correction (Pending: not run yet)

`src/posthoc_correction.py` asks whether a small correction of the label probabilities, fitted on the **validation** file only, changes the test scores. It is **post-hoc**: it does not change the model, it is not part of the main results, and its output goes to its own file, `results/posthoc_correction.json`.

- It fits one temperature (divides the log-probabilities) and one prior-shift weight per class (MEDIUM is the reference, weight 1) by minimising the log loss on the validation file.
- It applies the fitted numbers **unchanged** to the natural and the balanced test file.
- It reports accuracy, macro-F1 and ECE before and after, with 95% bootstrap intervals (1,000 resamples of the test examples, seed 42). Four rows: the saved answers, the raw argmax of the probabilities, the temperature alone (cannot change an answer) and the full correction.
- It stops if a validation id is also in a test file.
- There is only a natural validation file (1,000 examples). The fitted weights therefore follow the natural class mix, and the balanced test file may get worse. One seed. The interval covers the test sample, not the fit.

**Status: Pending.** The validation probabilities are still **not saved**: the Colab run for them could not start because the adapter was missing there. Without them `src/posthoc_correction.py` cannot run on real data, so `results/posthoc_correction.json` does not exist and the ledger rows stay Pending. The overconfidence it would try to correct is the one in this chart:

![Reliability chart of the fine-tuned model on the natural severity test file](../images/finetuned_05b_severity_test_reliability.png)

Natural test file: expected calibration error 0.141. Mean confidence is 0.590 and accuracy 0.449, so the model is overconfident.

The validation probabilities are **not saved anywhere yet**. The existing file `results/finetuned_05b_probs_predictions.jsonl` has probabilities for the two test files only. On Colab, run cell 1.9b of `notebooks/colab_experiments.ipynb` (after cell 0.4, or 0.4b if the adapter is not in Drive). It runs the command below on the validation file only, zips the result as `val_probs.zip` and downloads it. Unzip it into the project folder. The command, for reference:

```
!python -u src/evaluate.py --mode fine-tuned --adapter "$ADAPTER" $EVAL_ARGS --task severity --severity-test data/processed/severity_val.jsonl --save-label-probs --hallucination-n 0 --name finetuned_05b_val_probs
```

This writes `results/finetuned_05b_val_probs_predictions.jsonl`. The time of this command was not recorded. The same kind of run on the two test files (1,600 answers) is part of the 18 minutes that [the run sheet](../run-sheet.md) gives for the three full evaluations (an estimate, not measured), so 1,000 answers should take less than that. Then:

```
python src/posthoc_correction.py --selftest
python src/posthoc_correction.py
```

`--selftest` uses made-up numbers and writes nothing. It was run on the laptop and passed. The real run has not been done, so no value is reported here. The ledger rows are Pending until `results/posthoc_correction.json` exists.

## Why this works

**The idea.** Extra experiments are worth their cost when each one answers a question the main run left open. Writing the hypothesis, the acceptance check and what the result would show before the run keeps the reading of the result honest.

**A worked example from this repo.** The main run left three open questions, and each Tier 1 or Tier 2 item answers one: is the gap to TF-IDF larger than noise (paired test), does the label source in training change the NVD and CNA scores (label-source ablation), and did fine-tuning hurt general knowledge (ARC-Easy). Preference tuning (DPO) is recommended against: each severity example has one correct label out of 4, so a "preferred against rejected" pair would be the gold label against a wrong one. That is the same signal that supervised fine-tuning already uses, at a higher cost per step.

**Common mistakes.**
- Running many extra experiments without a question for each.
- Choosing an advanced method because it is advanced, not because the data has the signal it needs.

## Errors faced in this stage

None yet.

## What was learned

Pending. One lesson from planning: write the hypothesis and the acceptance check before the run, and decide what the result would show before seeing it.

## Navigation

Previous: [Stage 09: Results and model card](../stage-09-results-and-model-card/README.md) | [Home](../../README.md) | Next: none
