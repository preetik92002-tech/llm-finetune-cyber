# Metrics ledger

All metrics of the project in one place, by stage. Real values come from files in this repo. "Pending" means it has not run yet.

Home: [README](../README.md) | Docs index: [README](README.md) | Journal: [journal.md](journal.md)

> Update rule: after every run, update the affected table here, with the file the number came from.

## Stage 02: Data collection

Source: `src/collect.py` output. Each yearly file was checked by `validate_year_file()` and gives the same count. Also in `data/processed/stats_clean.json`.

| Year | CVEs downloaded |
|---|---|
| 2022 | 26,431 |
| 2023 | 30,949 |
| 2024 | 40,704 |
| 2025 | 49,972 |
| Total | 148,056 |

MITRE ATT&CK Enterprise (STIX): downloaded, 1 file.

## Stage 03: Data cleaning (CVE funnel)

Source: `data/processed/stats_clean.json`.

| Step | Records left |
|---|---|
| Read from raw files | 148,056 |
| Not rejected | 141,992 |
| Has CVSS v3 severity | 138,891 |
| Severity is not NONE | Pending (this filter was added after the run) |
| Description long enough | 138,874 |

Severity before dedup (138,874 records; re-counted from `cves_clean.jsonl`):

| Severity | Count | Share |
|---|---|---|
| CRITICAL | 19,911 | 14.3% |
| HIGH | 51,750 | 37.3% |
| MEDIUM | 64,383 | 46.4% |
| LOW | 2,828 | 2.0% |
| NONE | 2 | Dropped by the new filter (Pending re-run) |

Label source (who gave the CVSS score):

| Source | Count |
|---|---|
| NVD | 90,275 |
| CNA | 48,599 |

## Stage 04: Dataset building

### CVE severity dataset

Source: `data/processed/stats_cve.json` (run on the full cleaned data).

| Step | Records | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|---|
| Loaded | 138,874 | 19,911 | 51,750 | 64,383 | 2,828 |
| Only LOW, MEDIUM, HIGH, CRITICAL | 138,872 | 19,911 | 51,750 | 64,383 | 2,828 |
| After exact dedup | 131,326 | 19,539 | 48,150 | 60,919 | 2,718 |
| After near-dedup | 122,752 | 18,517 | 44,738 | 56,949 | 2,548 |

| Split | Before sampling | Final | CRITICAL | HIGH | MEDIUM | LOW | Removed by train-leak check |
|---|---|---|---|---|---|---|---|
| train | 72,517 | 7,343 | 2,000 | 2,000 | 2,000 | 1,343 | n/a |
| val | 9,378 | 1,000 | 127 | 386 | 470 | 17 | 0 |
| test (natural) | 40,857 | 1,000 | 127 | 337 | 510 | 26 | 0 |
| test (balanced) | n/a | 600 | 150 | 150 | 150 | 150 | n/a |

Label source (NVD / CNA):

| Split | Before sampling | Final |
|---|---|---|
| train | 61,647 / 10,870 | 6,170 / 1,173 |
| val | 4,634 / 4,744 | 496 / 504 |
| test (natural) | 15,634 / 25,223 | 379 / 621 |
| test (balanced) | n/a | 218 / 382 |

CNA share of each split (computed from the counts above): train 15.0% before and 16.0% after sampling; val 50.6% and 50.4%; natural test 61.7% and 62.1%; balanced test 63.7% after sampling.

Records removed by each CVE step (from the table above): NONE 2 (both CNA); exact duplicates 7,546; near-duplicates 8,574 (HIGH 3,412, MEDIUM 3,970, CRITICAL 1,022, LOW 170); train-leak check 0 from val and 0 from test.

Configured values (`configs/dataset.json`): train cap 2000 per class, val and test cap 1000, balanced test 150 per class, near-duplicate threshold 0.85, 128 permutations, 3-word shingles, seed 42. Train 2022-01-01 to 2024-09-30, validation 2024-10-01 to 2024-12-31, test 2025.

### ATT&CK dataset

Source: `data/processed/stats_attack.json`.

| Step | Count |
|---|---|
| Relationships in the STIX file | 21,822 |
| Active "uses" relationships | 18,975 |
| Source is a group, malware or tool and target is a technique | 16,423 |
| With a description | 16,423 |
| After cleaning (text not empty) | 16,423 |
| After removing duplicates (usable examples) | 16,423 |

| Split | Examples | Sources (groups / software) | Different techniques | Techniques not in train |
|---|---|---|---|---|
| train | 13,139 | 594 | 592 | 0 |
| val | 1,642 | 211 | 286 | 9 |
| test | 1,642 | 211 | 293 | 9 |

## Stage 05: Smoke test

| Item | Value |
|---|---|
| Training loss at the first and last logged step | 0.46 and 0.2003 (smoke test, 50 examples, not a result) |
| Run time | 48.58 s for 20 steps on a Tesla T4 (smoke test, not a result) |
| Adapter saved | Yes, on Colab (not in this repository) |

Source: `results/smoke/smoke_test_log.txt`.

## Stage 06: QLoRA training (main run)

One run, one seed (42), `configs/qlora_05b.yaml`, Colab Tesla T4, fp16. Smoke tests are not part of this table.

| Item | Value | Source |
|---|---|---|
| Training examples (severity + ATT&CK) | 4,000 + 2,000 = 6,000 | `results/train_qlora_05b_summary.json` |
| Examples longer than 512 tokens (cut at the end) | 50 of 6,000 (0.8%) | same |
| Optimizer steps | 744. The plan said 750. **Dropped count confirmed, cause not confirmed.** TRL's step "Dropping fully masked examples" removed 50 of 6,000 examples (5,950 left, 1,488 batches of 4, 372 steps per epoch, 744 for 2 epochs). Source: the output of notebook cell 1.11 (`src/diagnose_run.py --trl`, read-only), as reported by the author; the raw output is not in the repo. The earlier explanation (in all 50 long examples the prompt alone fills 512 tokens) is **not supported**: the author's own check found 0 prompts longer than 512 tokens. An earlier laptop recount (hand-written chat template) said the opposite, and it is superseded. Why 50 examples were fully masked is not known. The ablation runs (1 epoch) had 372, 248, 187, 225 and 371 steps; the number dropped in them was not measured. | same, and `results/train_qlora_05b.json` |
| Training time | 1746 s. The 10-step test estimated about 31 min for the full run. | same, from the text log |
| Mean training loss | 0.5353 | same, from the text log |
| Training speed | 6.816 examples per second, 0.426 steps per second | same |
| First and last logged loss | 2.613 (step 1) and 0.4157 (step 744) | `results/train_qlora_05b.json`, `log_history` |
| Mean of the first 50 and the last 50 logged losses | 1.477 and 0.307 (computed) | same |
| Steps with a `nan` gradient norm | 3 of 744 (steps 1, 3 and 16). The step counter and loss still advanced. The fp16 loss scaler skips steps with non-finite gradients; not confirmed here. | same |

**About the files.** `results/train_qlora_05b.json` was overwritten after the run: the resume cell was run on the finished run, and the script rewrote the file with a run time of 0.0047 s and a loss of 0. Its `log_history` (744 loss entries) is intact. It was checked against the text log, and all 744 entries agree. The run time and mean loss in this table come from the text log and are stored in `results/train_qlora_05b_summary.json` (field `"source": "text log"`). The old file was not edited. See [E23](errors-and-fixes.md#e23).

![Training loss](images/training_loss.png)

## Stage 07: Evaluation

Settings for every row: greedy decoding, 32 new tokens, batch size 8, seed 42, 4-bit loading, fp16 (see [evaluation-protocol.md](evaluation-protocol.md)). Source files: `results/zeroshot_05b.json`, `fewshot_05b.json`, `finetuned_05b.json`, `baseline_majority.json`, `baseline_tfidf.json`.

### Severity, natural test file (n = 1,000; NVD n = 379, CNA n = 621)

| Model | Accuracy | Macro-F1 | NVD acc | NVD F1 | CNA acc | CNA F1 | Unparseable |
|---|---|---|---|---|---|---|---|
| Always MEDIUM | 0.510 | 0.169 | 0.517 | 0.170 | 0.506 | 0.168 | none |
| TF-IDF + logistic regression | 0.535 | 0.448 | 0.628 | 0.493 | 0.478 | 0.397 | none |
| Zero-shot base | 0.127 | 0.057 | 0.185 | 0.079 | 0.092 | 0.042 | 4 |
| Few-shot base (4 examples) | 0.418 | 0.250 | 0.454 | 0.295 | 0.396 | 0.181 | 4 |
| Fine-tuned | 0.448 | 0.400 | 0.472 | 0.427 | 0.433 | 0.376 | 3 |

### Severity, balanced test file (n = 600; NVD n = 218, CNA n = 382)

| Model | Accuracy | Macro-F1 | NVD acc | NVD F1 | CNA acc | CNA F1 | Unparseable |
|---|---|---|---|---|---|---|---|
| Always MEDIUM | 0.250 | 0.100 | 0.243 | 0.098 | 0.254 | 0.101 | none |
| TF-IDF + logistic regression | 0.552 | 0.549 | 0.674 | 0.638 | 0.482 | 0.490 | none |
| Zero-shot base | 0.252 | 0.104 | 0.385 | 0.140 | 0.175 | 0.078 | 3 |
| Few-shot base (4 examples) | 0.333 | 0.277 | 0.399 | 0.329 | 0.296 | 0.203 | 2 |
| Fine-tuned | 0.483 | 0.485 | 0.546 | 0.520 | 0.448 | 0.454 | 1 |

The fine-tuned model is below TF-IDF on both files. One run, one seed. The paired test is in the Tier 1 section below.

Macro-F1 gap between NVD and CNA labels (NVD minus CNA, computed): fine-tuned 0.051 (natural) and 0.066 (balanced); TF-IDF 0.096 (natural) and 0.148 (balanced).

### Severity: F1 per class

| Model, file | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|
| Zero-shot, natural (n = 127, 337, 510, 26) | 0.226 | 0.000 | 0.000 | 0.000 |
| Few-shot, natural | 0.312 | 0.029 | 0.634 | 0.023 |
| Fine-tuned, natural | 0.474 | 0.450 | 0.514 | 0.164 |
| Zero-shot, balanced (n = 150 each) | 0.402 | 0.000 | 0.000 | 0.013 |
| Few-shot, balanced | 0.380 | 0.013 | 0.432 | 0.281 |
| Fine-tuned, balanced | 0.627 | 0.346 | 0.449 | 0.520 |

Distribution of the fine-tuned answers on the natural test file: HIGH 369, CRITICAL 194, MEDIUM 253, LOW 181, none 3 (gold: MEDIUM 510, HIGH 337, CRITICAL 127, LOW 26). Of the 181 LOW answers, 17 were right. On the balanced file the model answered LOW 150 times (78 right) for 150 true LOW examples. A possible reason for the many LOW answers on the natural file is the balanced training set (25% LOW); not tested.

### ATT&CK (n = 1,642)

| Model | Exact match | Parent technique | Unparseable | Predicted ids not in our data |
|---|---|---|---|---|
| Zero-shot base | 0.000 | 0.000 | 1,642 | 0 |
| Few-shot base | 0.000 | 0.000 | 17 | 1,617 |
| Fine-tuned | 0.421 | 0.572 | 0 | 45 |

### Made-up CVE ids (50 per model)

| Model | Gave a severity | Answered like a refusal |
|---|---|---|
| Zero-shot base | 50 of 50 | 0 |
| Few-shot base | 50 of 50 | 0 |
| Fine-tuned | 50 of 50 | 0 |

### Tier 1 checks

**Paired test against TF-IDF**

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

**Calibration**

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
| Adapter folder size on disk | 244.0 MB for all files in the folder (the script sums every file, subfolders included). The adapter weights alone are about 35.2 MB in float32 (computed). What else is in the folder was not checked. Cell 1.11 ran on a placeholder folder that held only `adapter_config.json`, so its size is not used and the question is still open. | `results/merge_check.json` |
| 4-bit against fp16 inference, same 300 natural test examples | 4-bit: accuracy 0.453, macro-F1 0.396, peak GPU memory 1,874 MB, about 20.1 tokens per second. fp16: 0.440, 0.393, 2,404 MB, about 22.5 tokens per second. 250 of 300 outputs identical. | `results/precision_compare.json` |
| Forgetting check, 300 ARC-Easy questions | Base 0.640, fine-tuned 0.637; 15 questions only the fine-tuned model got right, 16 only the base; McNemar p = 1.0. No clear change was detected. | `results/forgetting_arc_easy.json` |
| Error analysis sample | 30 sampled mistakes of the natural file are in the CSV (24 one level off, 6 two levels off). **Draft** categories, not yet reviewed by the author: adjacent 11, text_too_vague 8, far 4, other 4, cna_style 3. The 4 "other" rows all carry VulDB wording in the text ("classified as critical", "declared as problematic") that the model seems to follow; this is a draft observation, possible reason not tested. Draft file: `results/error_analysis_finetuned_05b_severity_test_draft.csv`. | `results/error_analysis_finetuned_05b_severity_test.csv` |
| Answers with CVE ids | The re-run of the fine-tuned model saved ids for all 1,600 severity answers and reproduced the main scores exactly. The base-model re-runs (`zeroshot_05b_ids`, `fewshot_05b_ids`) also reproduce their main scores. | `results/finetuned_05b_probs.json` and the `*_ids.json` files |

**Severity, balanced test file: confusion matrix of the fine-tuned model**

| Gold \ answer | CRITICAL | HIGH | MEDIUM | LOW | unparseable |
|---|---|---|---|---|---|
| CRITICAL (150) | **95** | 44 | 2 | 9 | 0 |
| HIGH (150) | 43 | **56** | 30 | 20 | 1 |
| MEDIUM (150) | 7 | 39 | **61** | 43 | 0 |
| LOW (150) | 8 | 35 | 29 | **78** | 0 |

Of the 309 wrong answers that have a label, 228 are one level away and 81 two or more levels away (64 two, 17 three). 43 of the 150 LOW examples are answered as HIGH or CRITICAL (observation; possible reason not tested).

![Model comparison](images/evaluation_scores.png)

![NVD and CNA labels](images/evaluation_by_source.png)

## Stage 08: Ablations

Each ablation is **1 epoch**; the main run is 2 epochs, so the two are never in one table without a label. Planned in `configs/ablations/plan.yaml`.

| Run | Epochs | LoRA rank | Severity examples | Severity macro-F1, natural (all / NVD / CNA) | Balanced (all) | ATT&CK exact / parent | Steps, time, mean loss | Source |
|---|---|---|---|---|---|---|---|---|
| abl_r8_n4000 | 1 | 8 | 4,000 | 0.381 / 0.397 / 0.352 | 0.480 | 0.066 / 0.247 | 372, 872 s, 0.8251 | `results/abl_r8_n4000.json`, `results/ablations/train_abl_r8_n4000.json` |
| abl_r16_n4000 | 1 | 16 | 4,000 | 0.383 / 0.394 / 0.356 | 0.466 | 0.176 / 0.370 | 372, 857 s, 0.7638 | `results/abl_r16_n4000.json`, `results/ablations/train_abl_r16_n4000.json` |
| abl_r32_n4000 | 1 | 32 | 4,000 | 0.375 / 0.392 / 0.349 | 0.473 | 0.270 / 0.448 | 372, 881 s, 0.7153 | `results/abl_r32_n4000.json`, `results/ablations/train_abl_r32_n4000.json` |
| abl_r16_n2000 | 1 | 16 | 2,000 | 0.381 / 0.425 / 0.334 | 0.458 | 0.116 / 0.299 | 248, 593 s, 0.9468 | `results/abl_r16_n2000.json`, `results/ablations/train_abl_r16_n2000.json` |
| abl_r16_n1000 | 1 | 16 | 1,000 | 0.285 / 0.297 / 0.266 | 0.362 | 0.113 / 0.310 | 187, 426 s, 1.0601 | `results/abl_r16_n1000.json`, `results/ablations/train_abl_r16_n1000.json` |
| abl_cna16 | 1 | 16 | 1,600 (16% CNA) | 0.334 / 0.383 / 0.287 | 0.421 | 0.109 / 0.282 | 225, 545 s, 1.0117 | `results/abl_cna16.json`, `results/ablations/train_abl_cna16.json` |
| abl_cna50 | 1 | 16 | 1,600 (50% CNA) | 0.303 / 0.360 / 0.262 | 0.405 | 0.113 / 0.290 | 225, 530 s, 0.9728 | `results/abl_cna50.json`, `results/ablations/train_abl_cna50.json` |

One seed per run. Small differences (for example 0.381 and 0.383) may be noise, and no paired test was run between ablation runs. ATT&CK exact match is 0.066, 0.176 and 0.270 for rank 8, 16 and 32 in this table (one seed each). The two label-source runs (1,600 severity examples) are compared with each other only. The steps, time and mean loss columns come from the training files. The mean loss uses different data in each run, so it is not a quality score. For the planned and measured steps see [stage 08](stage-08-ablations/README.md#results-and-metrics).

**Optional, outside the plan: `abl_natural_mix`** (1 epoch, rank 16, 4,000 severity examples with the natural class mix, 2,000 ATT&CK examples). Source: `results/abl_natural_mix.json`, `results/ablations/train_abl_natural_mix.json` (371 steps, 862 s, mean loss 0.7532).

| Test | Macro-F1 (all / NVD / CNA) | Accuracy | MEDIUM true / predicted | MEDIUM precision / recall | LOW recall |
|---|---|---|---|---|---|
| Natural (n = 1,000) | 0.421 / 0.465 / 0.355 | 0.619 | 510 / 615 | 0.675 / 0.814 | 0.000 (0 of 26) |
| Balanced (n = 600) | 0.362 / 0.429 / 0.287 | 0.430 | 150 / 336 | 0.396 / 0.887 | 0.000 (0 of 150) |

Same settings, class-balanced training (`abl_r16_n4000`): natural 0.383, balanced 0.466, MEDIUM predicted 247 of 510 (recall 0.359). The main run (2 epochs) is not a match. ATT&CK exact 0.155, parent 0.322. ECE is not available for this run: label probabilities were not saved for it, and calibration was computed for the main run only. One seed.

**Optional seed check, outside the plan: `abl_r16_n1000` with three training seeds** (1 epoch, rank 16, 250 severity examples per class). Not part of the main table above.

| Training seed | Natural macro-F1 (all / NVD / CNA) | Balanced macro-F1 (all) | ATT&CK exact | MEDIUM answers on natural (true: 510) | Training time | Mean training loss |
|---|---|---|---|---|---|---|
| 42 (plan run `abl_r16_n1000`) | 0.285 / 0.297 / 0.266 | 0.362 | 0.113 | 213 | 426 s | 1.0601 |
| 43 | 0.245 / 0.282 / 0.215 | 0.362 | 0.133 | 113 | 426 s | 1.0636 |
| 44 | 0.334 / 0.380 / 0.293 | 0.379 | 0.108 | 392 | 433 s | 1.0819 |
| Spread (largest minus smallest) | 0.089 / 0.098 / 0.077 | 0.017 | 0.025 | 279 | | |

Sources: `results/abl_r16_n1000.json`, `results/abl_r16_n1000_seed43.json`, `results/abl_r16_n1000_seed44.json` and the matching `results/ablations/train_abl_r16_n1000*.json`. Every run is rank 16, 250 severity examples per class (about 1,000), 2,000 ATT&CK examples, 1 epoch. In each result file `run.seed` is 42: that is the **evaluation** seed. The **training** seed is `config.seed` in the training file (42, 43 and 44).

**What it shows.** On this one config the natural macro-F1 moves by 0.089 between seeds (0.245 to 0.334). The rank differences of the main table (0.375 to 0.383, a gap of 0.008) are inside that spread, so they cannot be told apart from noise. The same holds for the gap between the 2,000- and 4,000-example runs (0.381 and 0.383). The balanced macro-F1 moves much less (0.017), and the ATT&CK exact match by 0.025. The number of MEDIUM answers on the natural file moves from 113 to 392, so the "253 MEDIUM answers" of the main run is also seed-sensitive.

**What it does not show.** One config (1,000 severity examples), three seeds. The spread of a 4,000-example run may be smaller or larger, so I do not apply 0.089 to the other runs, and I do not call any rank or size effect real or noise. The ATT&CK rank gap (0.066, 0.176, 0.270) is larger than the 0.025 spread seen here, but it comes from other runs, so no claim is made. The seed changes the LoRA start values, the order of the examples and which 250 examples per class are picked, so these three effects are mixed. Three values are not an interval.

**Two runs of `abl_natural_mix`.** `results/abl_natural_mix.json` is the first run (11 Dec): 861.9 s, natural macro-F1 0.421, balanced 0.362. A second run with the same seed (12 Dec, not imported) took 847.2 s and gave 0.422 and 0.366, with mean loss 0.7532 in both. The 862 s above comes from the first run's log and json, and 847.2 s from the second run's log and json. Possible reason for the small differences, not tested: nondeterminism on the GPU.

For reference only (not an ablation, 2 epochs): `qlora_05b` severity macro-F1 0.400 natural and 0.485 balanced, ATT&CK exact 0.421, 744 steps in 1746 s.

## Stage 09: Results and model card

The model card is filled with the numbers of the main run. Its calibration and forgetting rows, the license and the Hub repository name are Pending.
