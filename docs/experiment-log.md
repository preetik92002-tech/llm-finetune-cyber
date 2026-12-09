# Experiment log

One row per run. A row is filled only from real files. "Planned" means the run has not happened. "Pending" means the value is not known yet. Smoke tests are listed apart and are never results.

Home: [README](../README.md) | Docs index: [README](README.md) | Plan: [roadmap-advanced.md](roadmap-advanced.md) | Protocol: [evaluation-protocol.md](evaluation-protocol.md) | Numbers with sources: [results-ledger.md](results-ledger.md)

> Update rule: after every run, fill its row (date, hardware, time, metrics, result file) and add a journal entry. Never overwrite a row of an older run: add a new row.

## Smoke tests (not results)

| Run | Config | Seed | Date | Hardware | Training time | Key numbers | File |
|---|---|---|---|---|---|---|---|
| smoke_test | `configs/smoke_test.yaml` | 42 | 2026-11-26 (day the log was committed) | Tesla T4 (from the log) | 48.58 s for 20 steps (from the log) | Mean training loss over the run 0.4215. 50 training examples only. This tests that the code runs. It says nothing about quality. | `results/smoke/smoke_test_log.txt` |

## Baselines (no language model)

| Run | Command | Seed | Date | Hardware | Training time | Key metrics | Result file | Status |
|---|---|---|---|---|---|---|---|---|
| baseline_majority | `python src/baseline_majority.py` | none | 2026-12-08 | laptop CPU | none | See the file. Values are in [results-ledger.md](results-ledger.md). | `results/baseline_majority.json` | Done |
| baseline_tfidf | `python src/baseline_tfidf.py` | 42 | not recorded | laptop CPU | not recorded | See the file. Values are in [results-ledger.md](results-ledger.md). | `results/baseline_tfidf.json`, `results/baseline_tfidf_predictions.jsonl` | Done |

## Main run and its evaluations

Hardware for all rows: Google Colab, Tesla T4, Python 3.13, fp16 (package versions in the [README](../README.md#reproduction)). The date of the Colab session was not recorded.

| Run | Config | Seed | Training time | Key metrics | Result file | Status |
|---|---|---|---|---|---|---|
| qlora_05b (training) | `configs/qlora_05b.yaml` | 42 | 1746 s, 744 steps (the plan said 750, cause unconfirmed) | Mean training loss 0.5353. Both values come from the text log, because the result json was overwritten ([E23](errors-and-fixes.md#e23)). | `results/train_qlora_05b_summary.json` (loss history: `results/train_qlora_05b.json`) | Done |
| zeroshot_05b | `src/evaluate.py --mode zero-shot` | 42 | none | Natural test macro-F1 0.057, balanced 0.104. ATT&CK exact 0.000 (1,642 unparseable). | `results/zeroshot_05b.json` | Done |
| fewshot_05b | `src/evaluate.py --mode few-shot --few-shot-k 4` | 42 | none | Natural test macro-F1 0.250, balanced 0.277. ATT&CK exact 0.000. | `results/fewshot_05b.json` | Done |
| finetuned_05b | `src/evaluate.py --mode fine-tuned` | 42 | none | Natural test macro-F1 0.400, balanced 0.485. ATT&CK exact 0.421, parent 0.572. Below TF-IDF on severity (0.448 and 0.549). | `results/finetuned_05b.json` | Done |

Evaluation settings of the three evaluation rows: greedy decoding, 32 new tokens, batch size 8, 4-bit loading, all test examples (no `--max-samples`). The answers of these three runs have no CVE ids.

## Tier 1: checks of the finished model

| Run | Command | Seed | Date | Hardware | Time | Key metrics | Result file | Status |
|---|---|---|---|---|---|---|---|---|
| finetuned_05b_probs | `src/evaluate.py --save-label-probs --task severity` | 42 | Pending | Pending | Pending | Pending | `results/finetuned_05b_probs.json` | Planned |
| significance | `src/significance.py` | 42 | Pending | CPU | Pending | Pending | `results/significance_finetuned_vs_tfidf.json` | Planned |
| error sample | `src/make_error_sample.py` | 42 | Pending | CPU | Pending | Pending | `results/error_analysis_finetuned_05b_severity_test.csv` | Planned |
| merge check | `src/merge_and_check.py` | 42 | Pending | Pending | Pending | Pending | `results/merge_check.json` | Planned |
| precision compare | `src/compare_precision.py` | 42 | Pending | Pending | Pending | Pending | `results/precision_compare.json` | Planned |
| forgetting (ARC-Easy) | `src/eval_forgetting.py` | 42 | Pending | Pending | Pending | Pending | `results/forgetting_arc_easy.json` | Planned |
| calibration | `src/calibration.py` | none | Pending | CPU | Pending | Pending | `results/calibration_finetuned_05b.json` | Planned |

## Tier 2: ablations (1 epoch each, own config and result file)

| Run | Config | Seed | Date | Hardware | Training time | Key metrics | Result file | Status |
|---|---|---|---|---|---|---|---|---|
| abl_r8_n4000 | `configs/ablations/abl_r8_n4000.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_r8_n4000.json` | Planned |
| abl_r16_n4000 | `configs/ablations/abl_r16_n4000.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_r16_n4000.json` | Planned |
| abl_r32_n4000 | `configs/ablations/abl_r32_n4000.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_r32_n4000.json` | Planned |
| abl_r16_n2000 | `configs/ablations/abl_r16_n2000.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_r16_n2000.json` | Planned |
| abl_r16_n1000 | `configs/ablations/abl_r16_n1000.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_r16_n1000.json` | Planned |
| abl_cna16 | `configs/ablations/abl_cna16.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_cna16.json` | Planned |
| abl_cna50 | `configs/ablations/abl_cna50.yaml` | 42 | Pending | Pending | Pending | Pending | `results/abl_cna50.json` | Planned |

## Tier 3

| Run | Status |
|---|---|
| Preference tuning (DPO) | Not planned. See the recommendation in [roadmap-advanced.md](roadmap-advanced.md#tier-3-preference-tuning-dpo---recommendation-skip). |
