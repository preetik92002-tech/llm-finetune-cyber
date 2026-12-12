# cyber-slm: fine-tuning a small language model on public cybersecurity data

**Summary.** This project fine-tunes a small language model (`Qwen/Qwen2.5-0.5B-Instruct`, 4-bit QLoRA, free Colab T4) on two tasks built from public data: predicting the CVSS v3 severity of a CVE from its description, and naming the MITRE ATT&CK technique that a behaviour description matches. The data pipeline, the baselines and one training run with its evaluation are done. In this single run (one seed) the fine-tuned model is clearly better than the base model and names ATT&CK techniques (exact match 0.421), but on CVE severity it is **below a simple TF-IDF baseline** (macro-F1 0.400 against 0.448 on the natural test file). Checks such as confidence intervals, calibration and the ablations are Pending. Every number in this repository comes from a file in `data/processed/` or `results/`, and anything that has not run says Pending.

## Contents

[Problem](#problem-statement) | [Pipeline](#pipeline) | [Status](#status) | [Results](#results) | [Limitations](#limitations) | [Reproduce](#reproduction) | [Structure](#repository-structure) | [License and attributions](#license-and-data-attributions)

Docs: [index](docs/README.md) | [one-page overview](docs/overview.md) | [study questions](docs/study-questions.md) | [completion checklist](docs/completion-checklist.md) | [journal](docs/journal.md) | [errors and fixes](docs/errors-and-fixes.md) | [metrics](docs/metrics.md) | [evaluation protocol](docs/evaluation-protocol.md) | [experiment log](docs/experiment-log.md) | [advanced roadmap](docs/roadmap-advanced.md) | [run sheet](docs/run-sheet.md) | [results ledger](docs/results-ledger.md) | [glossary](docs/glossary.md) | [model card](MODEL_CARD.md)

## Problem statement

Security teams read many short vulnerability texts. Two routine questions are "how severe is this CVE?" and "which ATT&CK technique does this behaviour describe?". A small model that runs on modest hardware could help to triage public text. The questions this project asks:

1. Can a 0.5B model, fine-tuned with a few thousand examples, beat a simple TF-IDF classifier on CVE severity? (In the first run: no. See Results.)
2. How well does it name ATT&CK techniques, including techniques of groups it has never seen?
3. How much do the answers depend on who scored the CVE (NVD or a CNA)?

The task is a classification written as text generation. The model is **not** meant to make real security decisions (see the [model card](MODEL_CARD.md)).

## Pipeline

![Project flow in four rows: built (data pipeline, baselines, QLoRA run, evaluation), deep checks done, experiments done, and planned next steps (post-hoc fix, Hub upload, write-up)](docs/images/project_flow.svg)

The picture shows what is built and measured, from the data pipeline to the seed check, and what is still planned: the post-hoc fix, the Hub upload and the write-up.

```mermaid
flowchart TD
    A["NVD API (CVEs 2022 to 2025)"] --> C["collect.py"]
    B["MITRE ATT&CK STIX"] --> C
    C --> D["data/raw"]
    D --> E["clean_cves.py"]
    E --> F["cves_clean.jsonl and stats_clean.json"]
    F --> G["build_cve_dataset.py"]
    D --> H["build_attack_dataset.py"]
    G --> I["severity train, val, test, test_balanced"]
    H --> J["attack train, val, test"]
    I --> K["baseline_majority.py and baseline_tfidf.py"]
    I --> L["train.py: smoke test, then QLoRA main run (Colab T4)"]
    J --> L
    L --> M["evaluate.py: zero-shot, few-shot, fine-tuned"]
    K --> N["significance.py: confidence intervals and paired test"]
    M --> N
    M --> O["Tier 1 checks: errors, merge, 4-bit vs fp16, forgetting, calibration"]
    L --> P["Tier 2 ablations: rank, data size, label source"]
    M --> Q["collect_results.py: facts with source files"]
    N --> Q
    O --> Q
    P --> Q
    Q --> R["Model card and optional Hub upload"]
```

## Status

| Stage | Status | Key metric | Page |
|---|---|---|---|
| 01 Setup | Done | Two requirements files (laptop and Colab) | [stage 01](docs/stage-01-setup/README.md) |
| 02 Data collection | Done | 148,056 CVEs read from the raw files; 21,822 ATT&CK relationships | [stage 02](docs/stage-02-data-collection/README.md) |
| 03 Data cleaning | Done | 138,872 clean CVE records | [stage 03](docs/stage-03-data-cleaning/README.md) |
| 04 Dataset building | Done | CVE 7,343 / 1,000 / 1,000 (+600 balanced test). ATT&CK 13,139 / 1,642 / 1,642 | [stage 04](docs/stage-04-dataset-building/README.md) |
| 05 Smoke test | Done (a code check, not a result) | Ran 20 steps on a Tesla T4 | [stage 05](docs/stage-05-smoke-test/README.md) |
| 06 QLoRA training | Done (one run, one seed) | 744 steps in 1746 s, mean training loss 0.5353 | [stage 06](docs/stage-06-qlora-training/README.md) |
| 07 Evaluation | Done (Tier 1 checks done, manual error sorting Pending) | Severity macro-F1 0.400 (natural), below TF-IDF by 0.047 [-0.076, -0.018]; ATT&CK exact 0.421 | [stage 07](docs/stage-07-evaluation/README.md) |
| 08 Ablations | Done for 7 of 7 runs (1 epoch each, one seed) | Severity macro-F1 0.285 to 0.383 natural | [stage 08](docs/stage-08-ablations/README.md) |
| 09 Results and model card | In progress (card filled from the main run and Tier 1) | See results | [stage 09](docs/stage-09-results-and-model-card/README.md) |
| 10 Extensions | In progress (Tier 1 done, Tier 2 7 of 7, seed check done; post-hoc correction Pending: the validation probabilities are not saved yet) | See checks | [stage 10](docs/stage-10-extensions/README.md) |

**Open items and their blockers.** Full table: [completion checklist](docs/completion-checklist.md#open-items-and-what-blocks-each-one). Nothing below is Done.
- **Validation probabilities and the post-hoc run:** blocked by the two adapter files, which are not in Colab. Author action: download them from the old Drive folder, upload them with cell 0.4b, run the validation-probability command ([stage 10](docs/stage-10-extensions/README.md#post-hoc-correction-pending-not-run-yet)). Needed file: `results/finetuned_05b_val_probs_predictions.jsonl`, then `results/posthoc_correction.json`.
- **Review of the 30 draft error labels:** blocked by the author's review of `results/error_analysis_finetuned_05b_severity_test_draft.csv`.
- **Hub repository name and license:** blocked by the author's decision. The model card and the upload need them.
- **Adapter on the Hub, article and posts:** not started.
- **Adapter folder size (244 MB) and the cause of the 50 dropped examples:** still unexplained.

## Results

One training run with one seed (`configs/qlora_05b.yaml`: 744 optimizer steps in 1746 s on a Tesla T4, mean training loss 0.5353). Paired tests and bootstrap intervals against TF-IDF are in [Checks and experiments](#checks-and-experiments). They measure test-set noise, not the noise of training with another seed. Test sets: the natural file (1,000 CVEs published in 2025, real class mix) and the balanced file (600, 150 per class). Macro-F1 is shown for all labels and split by who scored the CVE (NVD or CNA). Method, parsing rules and the fairness rule: [evaluation protocol](docs/evaluation-protocol.md). Every number has a source file in the [results ledger](docs/results-ledger.md).

![Model comparison](docs/images/evaluation_scores.png)

### CVE severity, natural test file (n = 1,000; NVD n = 379, CNA n = 621)

| Model | Accuracy | Macro-F1, all | Macro-F1, NVD labels | Macro-F1, CNA labels | Unparseable |
|---|---|---|---|---|---|
| Always MEDIUM (baseline) | 0.510 | 0.169 | 0.170 | 0.168 | none |
| TF-IDF + logistic regression (baseline) | 0.535 | **0.448** | 0.493 | 0.397 | none |
| Zero-shot base model | 0.127 | 0.057 | 0.079 | 0.042 | 4 |
| Few-shot base model (4 examples) | 0.418 | 0.250 | 0.295 | 0.181 | 4 |
| Fine-tuned model | 0.448 | 0.400 | 0.427 | 0.376 | 3 |

### CVE severity, balanced test file (n = 600; NVD n = 218, CNA n = 382)

| Model | Accuracy | Macro-F1, all | Macro-F1, NVD labels | Macro-F1, CNA labels | Unparseable |
|---|---|---|---|---|---|
| Always MEDIUM (baseline) | 0.250 | 0.100 | 0.098 | 0.101 | none |
| TF-IDF + logistic regression (baseline) | 0.552 | **0.549** | 0.638 | 0.490 | none |
| Zero-shot base model | 0.252 | 0.104 | 0.140 | 0.078 | 3 |
| Few-shot base model (4 examples) | 0.333 | 0.277 | 0.329 | 0.203 | 2 |
| Fine-tuned model | 0.483 | 0.485 | 0.520 | 0.454 | 1 |

**What the severity tables show.**
- The fine-tuned model is clearly above the zero-shot and few-shot base model on both test files.
- **The fine-tuned model is below the TF-IDF baseline on both test files** (macro-F1 0.400 against 0.448 on the natural file, 0.485 against 0.549 on the balanced file). This is one run with one seed. The paired test shows the gap is clear on macro-F1 for all labels (natural: -0.047, 95% interval -0.076 to -0.018; balanced: -0.064, -0.100 to -0.027) and for NVD labels, and not clear for CNA labels.
- On the natural test file the fine-tuned model has a smaller gap between NVD and CNA labels than TF-IDF (macro-F1 0.427 and 0.376, a gap of 0.051, against 0.493 and 0.397, a gap of 0.096). The balanced file shows the same direction (0.066 against 0.148). This is from one run and one seed.
- Per class (fine-tuned, F1): natural test CRITICAL 0.474, HIGH 0.450, MEDIUM 0.514, LOW 0.164 (only 26 LOW examples); balanced test CRITICAL 0.627, HIGH 0.346, MEDIUM 0.449, LOW 0.520.
- **Observation about LOW:** on the natural test file the fine-tuned model answered LOW 181 times, while only 26 of the 1,000 examples are LOW (17 of the 181 answers were right). On the balanced file it answered LOW 150 times for 150 true LOW examples (78 right). A possible reason is the class-balanced training set (LOW is 25% of the severity training examples); this was not tested.
- Baseline sources: `results/baseline_majority.json`, `results/baseline_tfidf.json`. Model sources: `results/zeroshot_05b.json`, `results/fewshot_05b.json`, `results/finetuned_05b.json`.

![NVD and CNA labels](docs/images/evaluation_by_source.png)

![Confusion matrix of the fine-tuned model on the natural severity test file](docs/images/finetuned_05b_severity_test_confusion.png)

Natural test file (n = 1,000): accuracy 0.448 and macro-F1 0.400. The model answered MEDIUM 253 times for 510 true MEDIUM examples.

![Confusion matrix of the fine-tuned model on the balanced severity test file](docs/images/finetuned_05b_severity_test_balanced_confusion.png)

Balanced test file (n = 600, 150 per class): accuracy 0.483 and macro-F1 0.485.

![Reliability chart of the fine-tuned model on the natural severity test file](docs/images/finetuned_05b_severity_test_reliability.png)

Natural test file: expected calibration error 0.141. Mean confidence is 0.590 and accuracy 0.449, so the model is overconfident.

![Reliability chart of the fine-tuned model on the balanced severity test file](docs/images/finetuned_05b_severity_test_balanced_reliability.png)

Balanced test file: expected calibration error 0.119. Mean confidence is 0.603 and accuracy 0.484.

### ATT&CK technique naming (test file n = 1,642)

| Model | Exact match | Parent technique match | Unparseable outputs | Predicted ids not in our data |
|---|---|---|---|---|
| Zero-shot base model | 0.000 | 0.000 | 1,642 | 0 |
| Few-shot base model | 0.000 | 0.000 | 17 | 1,617 |
| Fine-tuned model | 0.421 | 0.572 | 0 | 45 |

The fine-tuned model names the exact technique for 42.1% of the test examples, whose groups and software were not in the training data. 45 of its 1,642 predicted technique ids do not appear in the ATT&CK data of this project (they may be invented or may be real techniques that the data does not contain; this was not checked).

![Bar chart of ATT&CK exact match, parent technique match and unparseable outputs for the fine-tuned model](docs/images/finetuned_05b_attack_accuracy.png)

ATT&CK test file (n = 1,642): exact match 0.421, parent technique 0.572, unparseable 0.000.

### Made-up CVE ids

All three models gave a severity for 50 of 50 CVE ids that do not exist (years 2090 to 2099). None answered with a refusal. Fine-tuning did not change this.

### Training

| Item | Value | Source |
|---|---|---|
| Examples | 4,000 severity + 2,000 ATT&CK = 6,000 (50 are longer than 512 tokens) | `results/train_qlora_05b_summary.json` |
| Optimizer steps | 744 (the plan said 750). **Dropped count confirmed (50 of 6,000 fully masked examples, 5,950 left, 372 steps per epoch); cause not confirmed.** See [stage 06](docs/stage-06-qlora-training/README.md#results-and-metrics). | same |
| Training time | 1746 s (the 10-step test estimated about 31 min) | same, from the text log |
| Mean training loss | 0.5353 | same, from the text log |

`results/train_qlora_05b.json` holds the loss of every step (it is used for the loss chart), but its run time and mean loss were overwritten after the run by a resume of the finished run (0.0047 s and 0). The values above come from the text log of the first run. See [E23](docs/errors-and-fixes.md#e23).

![Training loss](docs/images/training_loss.png)

### Checks and experiments

Tier 1 ran on Colab after the main evaluation. Tier 2 has result files for 7 of 7 runs. Plans: [advanced roadmap](docs/roadmap-advanced.md). Details: [stage 07](docs/stage-07-evaluation/README.md#tier-1-checks-done-except-the-manual-error-sorting).

**Paired test, fine-tuned model against TF-IDF (macro-F1 difference, 95% bootstrap interval)**

| Test file, labels | n | Macro-F1 fine-tuned | Macro-F1 TF-IDF | Difference [95% interval] | Clear? | Accuracy difference [95% interval] | McNemar p (fine-tuned right / TF-IDF right) |
|---|---|---|---|---|---|---|---|
| Natural, all | 1,000 | 0.400 | 0.448 | -0.047 [-0.076, -0.018] | yes, lower | -0.087 [-0.118, -0.058] | 3.7e-08 (81 / 168) |
| Natural, NVD | 379 | 0.427 | 0.493 | -0.066 [-0.111, -0.020] | yes, lower | -0.156 [-0.211, -0.103] | 9.7e-08 (32 / 91) |
| Natural, CNA | 621 | 0.376 | 0.397 | -0.021 [-0.063, 0.016] | no clear difference | -0.045 [-0.082, -0.013] | 0.016 (49 / 77) |
| Balanced, all | 600 | 0.485 | 0.549 | -0.064 [-0.100, -0.027] | yes, lower | -0.068 [-0.103, -0.032] | 0.00053 (47 / 88) |
| Balanced, NVD | 218 | 0.520 | 0.638 | -0.118 [-0.190, -0.042] | yes, lower | -0.128 [-0.193, -0.060] | 0.0005 (17 / 45) |
| Balanced, CNA | 382 | 0.454 | 0.490 | -0.036 [-0.080, 0.007] | no clear difference | -0.034 [-0.079, 0.010] | 0.16 (30 / 43) |

Source: `results/significance_finetuned_vs_tfidf.json` (paired bootstrap, 1,000 resamples, seed 42; McNemar exact test). "Clear?" refers to the macro-F1 interval.

**Two tests, two questions.** The interval and McNemar's test do not measure the same thing.
- The **bootstrap interval is about macro-F1**, the average of the four per-class F1 scores. It asks: "if the test examples were a different sample, how much could the macro-F1 difference move?" If the whole interval is below 0, the fine-tuned model is clearly lower.
- **McNemar's test is about accuracy**, right or wrong per example. It looks only at the examples where exactly one model is right and asks: "does one model win these clearly more often than a coin toss would?" For the natural file, the fine-tuned model is right where TF-IDF is wrong on 81 examples, and TF-IDF is right where the fine-tuned model is wrong on 168.
- So the two can disagree. On the natural CNA group the macro-F1 interval includes 0 (no clear difference on macro-F1), but McNemar's p is 0.016 and the accuracy interval is below 0 (TF-IDF is right more often). On the balanced CNA group neither test shows a clear difference (interval includes 0, p = 0.16).

**In one sentence:** in this run with one seed the fine-tuned model is lower than TF-IDF on macro-F1 in all six groups; the gap is clear for all labels and for NVD labels on both test files, and not clear for CNA labels.

**Calibration (fine-tuned model)**

| Test file | Readable answers | ECE (10 bins) | Mean confidence | Accuracy | Top bin (0.9 to 1.0) |
|---|---|---|---|---|---|
| Natural | 997 of 1,000 | 0.141 | 0.590 | 0.449 | 103 answers, accuracy 0.874, mean confidence 0.948 |
| Balanced | 599 of 600 | 0.119 | 0.603 | 0.484 | 47 answers, accuracy 0.766, mean confidence 0.954 |

Source: `results/calibration_finetuned_05b.json`. Confidence = probability of the first token of the answered label, rescaled over the four labels (on average 0.992 and 0.994 of the probability went to those four first tokens).

The model is **overconfident**: its mean confidence (0.590 and 0.603) is higher than its accuracy (0.449 and 0.484). On both files every bin with more than 3 answers has accuracy below its confidence. One tiny bin is above the diagonal on each file (0.2 to 0.3: 2 answers on the natural file, 3 on the balanced file). Several bins hold fewer than 100 answers (for example 47 in the top bin of the balanced file), so a single bin is noisy. No cause is claimed.

**Other checks**

| Check | Result | Source |
|---|---|---|
| Merge the adapter into the fp16 base, 200 natural test examples | 196 of 200 identical outputs and labels; accuracy 0.455 (adapter) and 0.435 (merged); the 4 differences are listed in the file | `results/merge_check.json` |
| Trainable parameters | 8,798,208 = 1.75% of base + adapter (502,830,976, as counted by the merge check). Counted against the base alone (494,032,768, from the training log) it is 1.78%. Both are right; the denominators differ. | same, and the training log |
| Adapter folder size on disk | 244.0 MB for all files in the folder (the script sums every file, subfolders included). The adapter weights alone are about 35.2 MB in float32 (computed). What else is in the folder was not checked (cell 1.11 ran on a placeholder folder with only `adapter_config.json`). | `results/merge_check.json` |
| 4-bit against fp16 inference, same 300 natural test examples | 4-bit: accuracy 0.453, macro-F1 0.396, peak GPU memory 1,874 MB, about 20.1 tokens per second. fp16: 0.440, 0.393, 2,404 MB, about 22.5 tokens per second. 250 of 300 outputs identical. | `results/precision_compare.json` |
| Forgetting check, 300 ARC-Easy questions | Base 0.640, fine-tuned 0.637; 15 questions only the fine-tuned model got right, 16 only the base; McNemar p = 1.0. No clear change was detected. | `results/forgetting_arc_easy.json` |
| Error analysis sample | 30 sampled mistakes of the natural file are in the CSV (24 one level off, 6 two levels off). **Draft** categories, not yet reviewed by the author: adjacent 11, text_too_vague 8, far 4, other 4, cna_style 3. The 4 "other" rows all carry VulDB wording in the text ("classified as critical", "declared as problematic") that the model seems to follow; this is a draft observation, possible reason not tested. Draft file: `results/error_analysis_finetuned_05b_severity_test_draft.csv`. | `results/error_analysis_finetuned_05b_severity_test.csv` |
| Answers with CVE ids | The re-run of the fine-tuned model saved ids for all 1,600 severity answers and reproduced the main scores exactly. The base-model re-runs (`zeroshot_05b_ids`, `fewshot_05b_ids`) also reproduce their main scores. | `results/finetuned_05b_probs.json` and the `*_ids.json` files |

**Ablations (Tier 2, each 1 epoch).** All 7 planned runs have result files. Each run has one seed, so a small difference may be noise. The runs use 1 epoch while the main run uses 2, so they are not in the result tables above ([stage 08](docs/stage-08-ablations/README.md#results-and-metrics)). Training times are in [stage 08](docs/stage-08-ablations/README.md#results-and-metrics).

| Run (1 epoch) | Group | Planned steps | Natural macro-F1 / balanced macro-F1 / ATT&CK exact |
|---|---|---|---|
| `abl_r8_n4000` | rank | 375 | 0.381 / 0.480 / 0.066 |
| `abl_r16_n4000` | rank | 375 | 0.383 / 0.466 / 0.176 |
| `abl_r32_n4000` | rank | 375 | 0.375 / 0.473 / 0.270 |
| `abl_r16_n2000` | size | 250 | 0.381 / 0.458 / 0.116 |
| `abl_r16_n1000` | size | 187 | 0.285 / 0.362 / 0.113 |
| `abl_cna16` | label source | 225 | 0.334 / 0.421 / 0.109 |
| `abl_cna50` | label source | 225 | 0.303 / 0.405 / 0.113 |

In this table ATT&CK exact match is 0.066, 0.176 and 0.270 for rank 8, 16 and 32 (one seed). The label-source runs use 1,600 severity examples and are compared with each other only. Optional run outside the plan, `abl_natural_mix` (training file with the natural class mix): natural 0.421, balanced 0.362, MEDIUM answered 615 times for 510 true MEDIUM, LOW never answered correctly. One seed; see [stage 08](docs/stage-08-ablations/README.md).

![Three charts of natural-test macro-F1 for the ablation runs: by number of severity examples, by LoRA rank and by CNA share in training](docs/images/ablations.png)

Natural-test macro-F1, one seed per point: 0.285, 0.381 and 0.383 for 1,000, 2,000 and 4,000 severity examples; 0.381, 0.383 and 0.375 for rank 8, 16 and 32; with 16% and 50% CNA labels in training the NVD scores are 0.383 and 0.360 and the CNA scores 0.287 and 0.262. The seed check below shows a spread of 0.089 on one config, so small differences may be noise.

**Seed check (optional, outside the plan).** `abl_r16_n1000` was trained with three training seeds. Natural macro-F1 is 0.285, 0.245 and 0.334 for seeds 42, 43 and 44 (a spread of 0.089), balanced 0.362, 0.362 and 0.379, ATT&CK exact 0.113, 0.133 and 0.108. The rank differences of the table above (0.375 to 0.383) are inside this spread. It is one config and three seeds, so it is not applied to the other runs. Details: [stage 08](docs/stage-08-ablations/README.md).

**How to read these results.** Each group changes one thing and keeps the rest fixed.
- **Rank** (`abl_r8_n4000`, `abl_r16_n4000`, `abl_r32_n4000`): the size of the adapter. Does a bigger adapter help? Alpha changes with the rank (alpha = 2 x rank), as in the main run.
- **Size** (`abl_r16_n1000`, `abl_r16_n2000`, `abl_r16_n4000`): the number of severity training examples. Does more data help? Fewer examples also means fewer steps.
- **Label source** (`abl_cna16`, `abl_cna50`): the share of CNA labels in training (16% or 50%), with the same 1,600 examples per set and the same class balance. Does more CNA training data change the NVD and CNA scores?

Every run has 1 epoch, seed 42 and the same evaluation files (natural test 1,000 examples, balanced test 600, ATT&CK test 1,642). There is one seed per run, so a small difference between two runs may be noise. No paired test between ablation runs has been run. Compare runs inside a group, and never with the main run (2 epochs) without saying so.

| Experiment | Status |
|---|---|
| Paired test against TF-IDF | Done |
| Per-class F1 and confusion matrices | Done |
| Error analysis of 30 sampled mistakes | Sample written; draft categories written, review by the author Pending |
| Merge check, adapter size, trainable parameters | Done |
| 4-bit against fp16 inference | Done |
| Forgetting check on ARC-Easy (300 questions) | Done |
| Calibration | Done |
| LoRA rank 8, 16, 32 (1 epoch) | 1 of 3 done (rank 16) |
| Training data size 1,000, 2,000, 4,000 (1 epoch) | 1 of 3 done (4,000) |
| Label source: 16% against 50% CNA in training (1 epoch) | Planned |
| Preference tuning (DPO) | Not planned (skip, see roadmap) |

### Data, from `data/processed/stats_*.json`

| Item | Value |
|---|---|
| CVEs read from the raw NVD files (2022 to 2025) | 148,056 |
| Clean CVE records (not rejected, v3 severity, not NONE, description long enough) | 138,872 |
| After exact and near-duplicate removal | 122,752 |
| Severity files: train / validation / natural test / balanced test | 7,343 / 1,000 / 1,000 / 600 |
| ATT&CK usable examples; train / validation / test | 16,423; 13,139 / 1,642 / 1,642 |
| CNA share of labels: final train / natural test | 16.0% / 62.1% |

![CVE data funnel](docs/images/cve_funnel.png)

![Label source per split](docs/images/label_source_per_split.png)

## Limitations

- **The fine-tuned model is below the TF-IDF baseline on severity.** In this single run with one seed the fine-tuned model has macro-F1 0.400 against 0.448 for TF-IDF on the natural test file, and 0.485 against 0.549 on the balanced file. The paired bootstrap interval of the difference is below 0 for all labels and NVD labels on both files, and includes 0 for CNA labels. The model is clearly better than the base model without fine-tuning, and it is the only model that names ATT&CK techniques.
- **One training run, one seed.** The bootstrap intervals show how much a score could move with other test examples, not how much it would move with another training seed. The test files are small (1,000 and 600 severity examples).
- **The model is overconfident.** Mean confidence 0.590 against accuracy 0.449 on the natural file (ECE 0.141), 0.603 against 0.484 on the balanced file (ECE 0.119). Its confidence should not be used as a probability of being right.
- **The label source shifts between train and test.** CNA scores are 16.0% of the final train set and 62.1% of the natural test set. A lower score on the test set could come from this shift and not from the model. The reason for the shift has not been studied. Every severity metric is therefore reported for all, NVD-only and CNA-only samples, and one planned ablation changes the CNA share in training. All models, and TF-IDF, score higher on NVD-labelled than on CNA-labelled examples.
- **Over-predicting LOW, under-predicting MEDIUM on the natural test file.** The fine-tuned model answered LOW 181 times for 26 true LOW examples, and MEDIUM 253 times for 510 true MEDIUM examples. A possible reason is the class-balanced training set (25% per class) against a natural test file that is 51% MEDIUM; not tested.
- **The model answers for CVE ids that do not exist.** All three models gave a severity for 50 of 50 made-up ids. Do not use it where a made-up or unknown input is possible.
- **Small model.** 0.5 billion parameters, trained on 4,000 severity and 2,000 ATT&CK examples. Results do not carry over to larger models or other data.
- **Public data only.** NVD and MITRE ATT&CK. The model has not seen private or internal security data and must not be given any.
- **The test set is 2025 only.** The split is by time, which is fair, but the results say nothing about CVEs of other years or about changes in writing style over time.
- **Labels are CVSS scores, not ground truth.** They are partly a judgement and come from two kinds of scorers.
- **Uneven classes and small test files.** LOW is about 2% of the cleaned CVEs, and the natural test file holds only 26 LOW examples, so scores on LOW are noisy. The balanced test file helps but has only 600 examples.
- **ATT&CK covers the Enterprise matrix only,** and each example has one technique as the answer. 45 of 1,642 predicted technique ids are not in the project's data.
- **Training record.** The run time and mean loss of the main run come from the text log, because the result file was overwritten ([E23](docs/errors-and-fixes.md#e23)). The run had 744 steps while the plan said 750; TRL dropped 50 of 6,000 fully masked examples (confirmed by cell 1.11); why they were fully masked is not confirmed.
- **The answers of the main evaluation have no CVE ids.** A re-run saved them for the paired tests, the error sample and calibration, and it reproduced the main scores exactly ([E25](docs/errors-and-fixes.md#e25)).
- **English only.**
- **Not for real security decisions.** The model can be confidently wrong. See the [model card](MODEL_CARD.md).

## Reproduction

All data steps run on a laptop (8 GB RAM). Training and evaluation run on a Google Colab T4. Run commands from the project folder. Step-by-step commands, what success looks like and how to resume: [run sheet](docs/run-sheet.md).

**Seeds.** All seeds are 42: dataset building (`configs/dataset.json`), training (`seed` in every config), evaluation (`--seed`, default 42), few-shot examples, fake CVE ids, bootstrap resamples (1,000), error sample.

**Versions.**

| Where | Package versions |
|---|---|
| Laptop, data stages (read from the installed packages on 2026-12-08) | Python 3.11.6, requests 2.33.1, python-dotenv 1.2.2, datasketch 2.0.0, PyYAML 6.0.3, scikit-learn 1.8.0, matplotlib 3.10.9, numpy 2.4.4 |
| Colab T4, training and evaluation (printed by cell 3 of the main run) | Python 3.13, torch 2.14.1+cu130, transformers 5.24.1, trl 1.19.0, peft 0.22.0, bitsandbytes 0.50.2, datasets 5.0.1, accelerate 1.16.0, scikit-learn 1.6.1. The versions of wandb, matplotlib and pyyaml were not recorded. |

`requirements-train.txt` is pinned to the Colab versions above (except torch, which Colab provides, and the three packages that were not recorded). `requirements-data.txt` is not pinned.

**Laptop (data stages)**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-data.txt
python src\collect.py
python src\clean_cves.py
python src\build_cve_dataset.py
python src\build_attack_dataset.py
python src\check_dataset_unchanged.py --compare
python src\baseline_majority.py
python src\baseline_tfidf.py
python src\make_figures.py
```

`collect.py` is slow without an NVD API key (put `NVD_API_KEY=<key>` in `.env` to be faster; never commit it). `build_cve_dataset.py` needs several GB of free RAM. Save the dataset fingerprints before a rebuild with `python src\check_dataset_unchanged.py --save`.

**Colab (training and evaluation)**: open `notebooks/colab_main_run.ipynb` (smoke test, training, evaluation, baselines), then `notebooks/colab_experiments.ipynb` (Tier 1 and Tier 2 experiments). Tokens come from Colab Secrets, never from the notebook.

## Repository structure

```
README.md                  this file
MODEL_CARD.md              draft model card (main-run numbers filled, other checks Pending)
configs/                   dataset.json, smoke_test.yaml, qlora_05b.yaml, qlora_main.yaml
configs/ablations/         plan.yaml and one config per ablation run
data/raw/                  downloads (not in git)
data/processed/            dataset files and stats_*.json
docs/                      learning story, protocol, roadmap, run sheet, stage pages, charts
notebooks/                 colab_main_run.ipynb, colab_experiments.ipynb, run_on_colab.ipynb
results/                   result files (json, png, md); smoke/ holds smoke-test logs
src/collect.py             download NVD and ATT&CK data
src/clean_cves.py          clean the CVE records, write stats_clean.json
src/build_cve_dataset.py   dedup, split by date, sample, write the severity files
src/build_attack_dataset.py  build the ATT&CK files, split by group
src/check_dataset_unchanged.py  fingerprints of the dataset files
src/train.py               QLoRA training
src/evaluate.py            zero-shot, few-shot and fine-tuned evaluation
src/baseline_*.py          majority and TF-IDF baselines
src/significance.py        bootstrap intervals and paired tests
src/make_error_sample.py   30 sampled mistakes for manual sorting
src/calibration.py         expected calibration error and reliability chart
src/merge_and_check.py     merge the adapter and compare outputs
src/compare_precision.py   4-bit against fp16
src/eval_forgetting.py     ARC-Easy forgetting check
src/make_label_source_sets.py  training sets with different CNA shares
src/run_ablations.py       run the planned ablations and build the table
src/summarize_results.py   result tables
src/collect_results.py     every number with its source file -> docs/results-ledger.md
src/make_figures.py        charts for the docs
src/upload_to_hub.py       optional upload of the adapter and the card
```

## License and data attributions

- **License of this code: Pending (to be chosen by the author).** No LICENSE file has been added yet.
- **NVD.** CVE data and CVSS scores come from the NVD API. This product uses the NVD API but is not endorsed or certified by the NVD. Source: [NVD terms of use](https://nvd.nist.gov/developers/terms-of-use).
- **MITRE ATT&CK.** The ATT&CK Enterprise data is used under MITRE's terms of use, which allow use for research, development and commercial purposes if the copyright notice and the license text are reproduced: "© The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation." ATT&CK® is a registered trademark of The MITRE Corporation. The license text was read in copies on other sites and the official terms page could not be loaded: to be verified by the author at [attack.mitre.org](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/).
- **Base model.** `Qwen/Qwen2.5-0.5B-Instruct` is under the Apache-2.0 license according to the front matter of its official model card (checked on 2026-12-08). The author should confirm it again before publishing.
- **ARC-Easy** (forgetting check only, downloaded at run time, not stored): `allenai/ai2_arc`, CC BY-SA 4.0 according to its dataset card.
