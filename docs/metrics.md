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
| Optimizer steps | 744. The plan said 750 (375 per epoch). Cause unconfirmed. The log shows epoch 1.0 at step 372. | same, and `results/train_qlora_05b.json` |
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

The fine-tuned model is below TF-IDF on both files. One run, one seed, no significance test yet.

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

### Checks that are Pending

| Check | Status |
|---|---|
| Bootstrap intervals and paired tests (needs answers with CVE ids) | Pending |
| Error analysis of 30 sampled mistakes | Pending |
| Merge check, adapter size, trainable parameters | Pending |
| 4-bit against fp16 | Pending |
| Forgetting check on ARC-Easy | Pending |
| Calibration | Pending |

The predictions of the main evaluation have no CVE ids, so these checks need a new evaluation run ([run sheet](run-sheet.md)).

![Model comparison](images/evaluation_scores.png)

![NVD and CNA labels](images/evaluation_by_source.png)

## Stage 08: Ablations

Planned in `configs/ablations.yaml` (5 runs, one change at a time).

| Run | LoRA rank | Severity examples | Severity macro-F1 | ATT&CK exact match |
|---|---|---|---|---|
| r8_n2000 | 8 | 2000 | Pending | Pending |
| r16_n2000 | 16 | 2000 | Pending | Pending |
| r64_n2000 | 64 | 2000 | Pending | Pending |
| r16_n500 | 16 | 500 | Pending | Pending |
| r16_n5000 | 16 | 5000 | Pending | Pending |

## Stage 09: Results and model card

The model card is filled with the numbers of the main run. Its ablation, calibration and forgetting rows, the license and the Hub repository name are Pending.
