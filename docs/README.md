# Documentation index

> **Update rule: after every future change to code or data, update the affected docs section and add an entry to [journal.md](journal.md).** After every run, also fill the row in [experiment-log.md](experiment-log.md) and run `python src/collect_results.py --write docs/results-ledger.md`. Numbers must come from files in this repo (`data/processed/stats_*.json`, `results/*.json`, `configs/`). If something has not run yet, write "Pending". Never put secrets, tokens, e-mail addresses or local paths with a user name in the docs.

Home: [project README](../README.md)

## Start here

| Page | What it is |
|---|---|
| [journal.md](journal.md) | The learning story, one entry per work session: what was tried, what went wrong, the cause, the fix, what was learned |
| [errors-and-fixes.md](errors-and-fixes.md) | Table of every error: symptom, text, cause, fix, check, lesson |
| [metrics.md](metrics.md) | All metrics by stage. Real values only, otherwise "Pending" |
| [glossary.md](glossary.md) | Simple definitions of the terms used |
| [evaluation-protocol.md](evaluation-protocol.md) | Exact test files, metrics, decoding settings, parsing rules and the fairness rule |
| [experiment-log.md](experiment-log.md) | One row per run: config, seed, date, hardware, time, metrics, result file |
| [roadmap-advanced.md](roadmap-advanced.md) | Planned experiments beyond one run (Tier 1, Tier 2, Tier 3): hypothesis, command, metric, acceptance check, allowed claim |
| [error-analysis-template.md](error-analysis-template.md) | How to sort 30 sampled mistakes into fixed categories |
| [results-ledger.md](results-ledger.md) | Every reported number with its source file and status Done or Planned (generated, do not edit by hand) |
| [run-sheet.md](run-sheet.md) | Copy-and-paste steps for the laptop and for Colab, what success looks like, what to paste back, how to resume |
| [overview.md](overview.md) | The full flow on one page: data, splits, training, adapter, evaluation, analysis |
| [completion-checklist.md](completion-checklist.md) | What is left before the project is complete, each item with an acceptance check |
| [study-questions.md](study-questions.md) | Concept-check questions about fine-tuning, with short answers from this project |

## Stages

| Stage | Topic | Status |
|---|---|---|
| [01](stage-01-setup/README.md) | Setup | Done |
| [02](stage-02-data-collection/README.md) | Data collection | Done |
| [03](stage-03-data-cleaning/README.md) | Data cleaning | Done (re-run Pending) |
| [04](stage-04-dataset-building/README.md) | Dataset building | Done |
| [05](stage-05-smoke-test/README.md) | Smoke test | Done (a code check, not a result) |
| [06](stage-06-qlora-training/README.md) | QLoRA training | Done (one run, one seed) |
| [07](stage-07-evaluation/README.md) | Evaluation | Main evaluation done. Checks Pending |
| [08](stage-08-ablations/README.md) | Ablations | Metrics done for 7 of 7 runs. Training times Pending |
| [09](stage-09-results-and-model-card/README.md) | Results and model card | In progress (card filled from the main run) |
| [10](stage-10-extensions/README.md) | Extensions | Planned (nothing run) |

Each stage page has the same sections: goal, concepts, flowchart, what the code does, how to run, results and metrics, why this works (the idea, a worked example with numbers from this repo, common mistakes), errors faced, what was learned, navigation. The evaluation and results pages also have "What the results mean".

## Charts

Charts in `docs/images/` are made by `python src/make_figures.py` from the stats and results files. A chart is skipped when its input file does not exist yet. Run the script again after every run that changes a stats or results file.

| Image | Shows |
|---|---|
| `images/cve_funnel.png` | CVEs left after each cleaning step |
| `images/severity_per_split.png` | Severity class balance |
| `images/label_source_per_split.png` | NVD vs CNA label source |
| `images/attack_splits.png` | ATT&CK split sizes |
| `images/training_loss.png` | Training loss (appears after a training run) |
| `images/evaluation_scores.png` | Evaluation scores (appears after an evaluation run) |
