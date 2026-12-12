# Stage 10: Extensions

**Status:** In progress. Tier 1 is done except the manual sorting of the error sample. Tier 2: metrics done for 7 of 7 runs (training times Pending). Tier 3 is not planned.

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
