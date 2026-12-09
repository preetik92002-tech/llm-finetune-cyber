# Stage 07: Evaluation

**Status:** The main evaluation is done (zero-shot, few-shot and fine-tuned on both severity test files and the ATT&CK test file, plus the baselines). The checks after it (confidence intervals, paired test, error analysis, calibration and others) are Pending.

## Goal

This stage measures the base model and the fine-tuned model on the test files, and compares them.
Fine-tuning only counts if it beats the [baseline](../glossary.md#baseline).

## Concepts

- Three modes: **zero-shot** (just the question), **few-shot** (a few worked examples from the train files in the prompt) and **fine-tuned** (base model plus the adapter).
- **Accuracy** is the share of right answers. With uneven classes it can hide problems (LOW is about 2% of the data, see [stage 03](../stage-03-data-cleaning/README.md)).
- [Macro-F1](../glossary.md#macro-f1) averages the F1 score of each class, so a rare class counts as much as a common one.
- A [confusion matrix](../glossary.md#confusion-matrix) shows which class is mistaken for which.
- For ATT&CK, exact-match accuracy on the technique id and parent-technique accuracy are reported (`T1566` for `T1566.001`).
- Outputs that cannot be read as a label count as wrong and are counted separately as "unparseable".
- The [hallucination](../glossary.md#hallucination) check asks for the severity of CVE ids that do not exist (years 2090 to 2099). A good model says it does not know.
- The severity test runs on two files: the natural test file and `severity_test_balanced.jsonl`.
- **Every severity metric is reported three times:** on all samples, only on samples whose label came from the NVD, and only on samples whose label came from a CNA. Train is mostly NVD labels and the natural test file is mostly CNA labels ([stage 04](../stage-04-dataset-building/README.md)), so one number would mix two kinds of label. Each group also has its own sample count, so a tiny group is easy to spot.

## Flowchart

```mermaid
flowchart LR
    A["Test files"] --> B["Zero-shot base model"]
    A --> C["Few-shot base model"]
    A --> D["Base + adapter"]
    B --> E["Parse outputs"]
    C --> E
    D --> E
    E --> F["Accuracy, macro-F1, confusion matrix, unparseable count"]
    E --> G["ATT&CK exact and parent accuracy"]
    D --> H["Hallucination check with fake CVE ids"]
    F --> I["results/*.json and plots"]
    G --> I
    H --> I
```

## What the code does

[src/evaluate.py](../../src/evaluate.py):

- `load_model()`: loads the base model in 4-bit and attaches the adapter in fine-tuned mode.
- `pick_shots()` and `build_messages()`: build few-shot prompts from the train files.
- `generate()`: greedy generation in batches with the model's chat template.
- `parse_severity()` and `parse_technique()`: take the first severity word or technique id in the output, ignoring case.
- `severity_metrics()`: accuracy, accuracy on parseable outputs, macro-F1, per-class scores, the confusion matrix and the sample count `n`.
- `severity_by_source()`: runs `severity_metrics()` for all samples, for `cvss_source = nvd` and for `cvss_source = cna`. The result JSON keeps the all-samples numbers under `severity` and the three groups under `severity_by_source`. An empty group gives `n = 0` and no scores. If the test file has no source information, the JSON says so in a `note`.
- The source is read from a separate `meta` field of each test line (`{"id": ..., "cvss_source": ...}`). The chat `messages` are unchanged, and `train.py` ignores `meta`. The predictions file also stores `cvss_source` per example.
- `attack_metrics()`: exact-match and parent-technique accuracy, and how many predicted ids do not exist in the project's data.
- `hallucination_check()`: asks about made-up CVE ids and counts how often the model gives a severity anyway.
- `majority_baselines()`: two baselines that ignore the text. One always answers the most frequent label of the natural validation file. The other always answers MEDIUM. The train file is class-balanced, so three labels tie there, and "most frequent" would mean nothing. Both are measured on the test file being evaluated, with the NVD and CNA split.
- `check_adapter_matches_model()`: in fine-tuned mode, stops with a clear message if the adapter was trained on another base model than `--model`.
- By default the severity part runs on both test files (`severity_test.jsonl` and `severity_test_balanced.jsonl`) in one run. The results JSON keeps one entry per file under `severity_tests`, and `severity` and `severity_by_source` copy the first file.
- `warn_if_mostly_unparseable()`: when more than half of a task's outputs cannot be parsed, it prints 3 raw outputs.
- Saves `results/<name>.json`, a predictions file and the plots.

[src/baseline_tfidf.py](../../src/baseline_tfidf.py) is a second baseline that needs no GPU: TF-IDF word features and logistic regression, trained on `severity_train.jsonl` and evaluated on the natural and the balanced test file (accuracy, macro-F1 and the NVD/CNA breakdown). Run it on the laptop with `python src\baseline_tfidf.py`. It saves `results/baseline_tfidf.json`.

## How to run

On Colab:

```
python src/evaluate.py --mode zero-shot --model Qwen/Qwen2.5-1.5B-Instruct
python src/evaluate.py --mode few-shot --model Qwen/Qwen2.5-1.5B-Instruct --few-shot-k 4
python src/evaluate.py --mode fine-tuned --model Qwen/Qwen2.5-1.5B-Instruct --adapter outputs/qlora_main
```

Both severity test files are used by default. To use other files, add `--severity-test <file> <file>`. For a first check without severity data, add `--task attack`. The Colab notebook `notebooks/colab_main_run.ipynb` runs the three modes with the same seed, batch size, output length and 4-bit setting. The CPU baselines are `src/baseline_majority.py` and `src/baseline_tfidf.py`. `src/summarize_results.py` prints all tables from the result files. See the [run sheet](../run-sheet.md).

### Checks after the main evaluation

Planned and not run yet: confidence intervals and a paired test against TF-IDF (`src/significance.py`), 30 sampled mistakes (`src/make_error_sample.py`), calibration (`evaluate.py --save-label-probs` and `src/calibration.py`), merging the adapter, 4-bit against fp16, and a forgetting check on ARC-Easy. Plans, commands and what each result would show: [roadmap-advanced.md](../roadmap-advanced.md). Exact rules for every number: [evaluation-protocol.md](../evaluation-protocol.md).

## Results and metrics

One run per row, seed 42, one training run. No confidence intervals and no significance test yet. Source files: `results/zeroshot_05b.json`, `fewshot_05b.json`, `finetuned_05b.json`, `baseline_majority.json`, `baseline_tfidf.json`. The full tables, including the NVD and CNA accuracy and per-class F1, are in [metrics.md](../metrics.md#stage-07-evaluation).

| Metric | Always MEDIUM | TF-IDF | Zero-shot | Few-shot | Fine-tuned |
|---|---|---|---|---|---|
| Severity natural test (n = 1,000): accuracy | 0.510 | 0.535 | 0.127 | 0.418 | 0.448 |
| Severity natural test: macro-F1 | 0.169 | **0.448** | 0.057 | 0.250 | 0.400 |
| Severity natural test: macro-F1, NVD labels (n = 379) | 0.170 | 0.493 | 0.079 | 0.295 | 0.427 |
| Severity natural test: macro-F1, CNA labels (n = 621) | 0.168 | 0.397 | 0.042 | 0.181 | 0.376 |
| Severity balanced test (n = 600): accuracy | 0.250 | 0.552 | 0.252 | 0.333 | 0.483 |
| Severity balanced test: macro-F1 | 0.100 | **0.549** | 0.104 | 0.277 | 0.485 |
| Severity balanced test: macro-F1, NVD labels (n = 218) | 0.098 | 0.638 | 0.140 | 0.329 | 0.520 |
| Severity balanced test: macro-F1, CNA labels (n = 382) | 0.101 | 0.490 | 0.078 | 0.203 | 0.454 |
| Severity unparseable outputs, natural / balanced | none | none | 4 / 3 | 4 / 2 | 3 / 1 |
| ATT&CK exact match (n = 1,642) | not applicable | not applicable | 0.000 | 0.000 | 0.421 |
| ATT&CK parent technique | not applicable | not applicable | 0.000 | 0.000 | 0.572 |
| ATT&CK unparseable outputs | not applicable | not applicable | 1,642 | 17 | 0 |
| ATT&CK predicted ids not in our data | not applicable | not applicable | 0 | 1,617 | 45 |
| Made-up CVE ids answered with a severity (of 50) | not applicable | not applicable | 50 | 50 | 50 |

**Reading the table.**
- The fine-tuned model is clearly better than the base model on severity, and it is the only one that names ATT&CK techniques.
- It is **below the TF-IDF baseline** on severity in this single run (0.400 against 0.448, and 0.485 against 0.549). Whether the gap is larger than noise is not known: the paired test needs answers with CVE ids and has not been run.
- The zero-shot model answered CRITICAL for 995 of 1,000 natural test examples, so its scores say little. The few-shot model answered MEDIUM 685 times.
- The fine-tuned model answered LOW 181 times on the natural file, for 26 true LOW examples. A possible reason is the class-balanced training set; not tested.
- The ATT&CK baselines show how much the prompt format matters: zero-shot cannot produce a technique id at all (all 1,642 outputs unparseable), and few-shot produces ids that are almost all outside the data (1,617 of 1,642).
- All three models answered with a severity for all 50 made-up CVE ids.

![Model comparison](../images/evaluation_scores.png)

![NVD and CNA labels](../images/evaluation_by_source.png)

## Errors faced in this stage

- [E09](../errors-and-fixes.md#e09): the evaluation script also needs the Colab packages.
- [E25](../errors-and-fixes.md#e25): the predictions of the main evaluation have no CVE ids.
- [E24](../errors-and-fixes.md#e24): TF-IDF is stronger than the fine-tuned 0.5B model on severity (a finding, not a failure).

## What was learned

- Pick the metric before looking at results, and choose one that fits uneven classes.
- Count what cannot be parsed. Hiding it would flatter the model.
- A baseline is the only way to know if fine-tuning helped. Here the simple baseline was stronger on severity than the fine-tuned model, which is a useful result.
- Save the id of every example with its answer from the first run. Paired tests need it.

## Navigation

Previous: [Stage 06: QLoRA training](../stage-06-qlora-training/README.md) | [Home](../../README.md) | Next: [Stage 08: Ablations](../stage-08-ablations/README.md)
