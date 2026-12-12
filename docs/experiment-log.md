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
| qlora_05b (training) | `configs/qlora_05b.yaml` | 42 | 1746 s, 744 steps (the plan said 750; 50 of 6,000 fully masked examples dropped, confirmed; cause not confirmed) | Mean training loss 0.5353. Both values come from the text log, because the result json was overwritten ([E23](errors-and-fixes.md#e23)). | `results/train_qlora_05b_summary.json` (loss history: `results/train_qlora_05b.json`) | Done |
| zeroshot_05b | `src/evaluate.py --mode zero-shot` | 42 | none | Natural test macro-F1 0.057, balanced 0.104. ATT&CK exact 0.000 (1,642 unparseable). | `results/zeroshot_05b.json` | Done |
| fewshot_05b | `src/evaluate.py --mode few-shot --few-shot-k 4` | 42 | none | Natural test macro-F1 0.250, balanced 0.277. ATT&CK exact 0.000. | `results/fewshot_05b.json` | Done |
| finetuned_05b | `src/evaluate.py --mode fine-tuned` | 42 | none | Natural test macro-F1 0.400, balanced 0.485. ATT&CK exact 0.421, parent 0.572. Below TF-IDF on severity (0.448 and 0.549). | `results/finetuned_05b.json` | Done |

Evaluation settings of the three evaluation rows: greedy decoding, 32 new tokens, batch size 8, 4-bit loading, all test examples (no `--max-samples`). The answers of these three runs have no CVE ids.

## Tier 1: checks of the finished model

| Run | Command | Seed | Date | Hardware | Time | Key metrics | Result file | Status |
|---|---|---|---|---|---|---|---|---|
| finetuned_05b_probs | `src/evaluate.py --save-label-probs --task severity` | 42 | not recorded | Colab, Tesla T4 | not recorded | Same scores as the main evaluation; ids and label probabilities for all 1,600 severity answers. A CUDA out-of-memory warning was logged, the run finished ([E26](errors-and-fixes.md#e26)). | `results/finetuned_05b_probs.json` | Done |
| zeroshot_05b_ids, fewshot_05b_ids | `src/evaluate.py --task severity` (cell 1.2b) | 42 | not recorded | Colab, Tesla T4 | not recorded | Same scores as the main evaluation, with ids | `results/zeroshot_05b_ids.json`, `results/fewshot_05b_ids.json` | Done |
| significance | `src/significance.py` | 42 | not recorded | Colab CPU | not recorded | Macro-F1 difference against TF-IDF, natural all -0.047 [-0.076, -0.018]; below 0 in all six groups, interval excludes 0 except for the two CNA groups | `results/significance_finetuned_vs_tfidf.json` | Done |
| error sample | `src/make_error_sample.py` | 42 | not recorded | Colab CPU | not recorded | 30 sampled mistakes written (24 one level off, 6 two levels off). Draft categories (not reviewed): adjacent 11, text_too_vague 8, far 4, other 4, cna_style 3 | `results/error_analysis_finetuned_05b_severity_test.csv`, `results/error_analysis_finetuned_05b_severity_test_draft.csv` | Sample done, draft labels written, review Pending |
| merge check | `src/merge_and_check.py` | 42 | not recorded | Colab, Tesla T4 | not recorded | 196 of 200 identical; accuracy 0.455 adapter, 0.435 merged; 1.75% trainable; folder 244.0 MB | `results/merge_check.json` | Done |
| precision compare | `src/compare_precision.py` | 42 | not recorded | Colab, Tesla T4 | 23.2 s (4-bit) and 21.4 s (fp16) for 300 answers | 4-bit 0.396 macro-F1, 1,874 MB; fp16 0.393, 2,404 MB; 250 of 300 identical | `results/precision_compare.json` | Done |
| forgetting (ARC-Easy) | `src/eval_forgetting.py` | 42 | not recorded | Colab, Tesla T4 | not recorded | Base 0.640, fine-tuned 0.637, McNemar p = 1.0 | `results/forgetting_arc_easy.json` | Done |
| calibration | `src/calibration.py` | none | not recorded | Colab CPU | not recorded | ECE 0.141 natural, 0.119 balanced (overconfident) | `results/calibration_finetuned_05b.json` | Done |

## Tier 2: ablations (1 epoch each, own config and result file)

**How to read these results.** Each group changes one thing and keeps the rest fixed.
- **Rank** (`abl_r8_n4000`, `abl_r16_n4000`, `abl_r32_n4000`): the size of the adapter. Does a bigger adapter help? Alpha changes with the rank (alpha = 2 x rank), as in the main run.
- **Size** (`abl_r16_n1000`, `abl_r16_n2000`, `abl_r16_n4000`): the number of severity training examples. Does more data help? Fewer examples also means fewer steps.
- **Label source** (`abl_cna16`, `abl_cna50`): the share of CNA labels in training (16% or 50%), with the same 1,600 examples per set and the same class balance. Does more CNA training data change the NVD and CNA scores?

Every run has 1 epoch, seed 42 and the same evaluation files (natural test 1,000 examples, balanced test 600, ATT&CK test 1,642). There is one seed per run, so a small difference between two runs may be noise. No paired test between ablation runs has been run. Compare runs inside a group, and never with the main run (2 epochs) without saying so.

| Run | Config | Seed | Date | Hardware | Training time | Key metrics | Result file | Status |
|---|---|---|---|---|---|---|---|---|
| abl_r8_n4000 | `configs/ablations/abl_r8_n4000.yaml` | 42 | not recorded | Colab, Tesla T4 | 872 s (871.6), 372 steps, 1 epoch | Severity macro-F1 0.381 natural, 0.480 balanced; ATT&CK exact 0.066; mean training loss 0.8251 | `results/abl_r8_n4000.json`, `results/ablations/train_abl_r8_n4000.json` | Done |
| abl_r16_n4000 | `configs/ablations/abl_r16_n4000.yaml` | 42 | not recorded | Colab, Tesla T4 | 857 s (856.9), 372 steps, 1 epoch | Severity macro-F1 0.383 natural, 0.466 balanced; ATT&CK exact 0.176; mean training loss 0.7638 | `results/abl_r16_n4000.json`, `results/ablations/train_abl_r16_n4000.json` | Done |
| abl_r32_n4000 | `configs/ablations/abl_r32_n4000.yaml` | 42 | not recorded | Colab, Tesla T4 | 881 s (881.3), 372 steps, 1 epoch | Severity macro-F1 0.375 natural, 0.473 balanced; ATT&CK exact 0.270; mean training loss 0.7153 | `results/abl_r32_n4000.json`, `results/ablations/train_abl_r32_n4000.json` | Done |
| abl_r16_n2000 | `configs/ablations/abl_r16_n2000.yaml` | 42 | not recorded | Colab, Tesla T4 | 593 s (593.4), 248 steps, 1 epoch | Severity macro-F1 0.381 natural, 0.458 balanced; ATT&CK exact 0.116; mean training loss 0.9468 | `results/abl_r16_n2000.json`, `results/ablations/train_abl_r16_n2000.json` | Done |
| abl_r16_n1000 | `configs/ablations/abl_r16_n1000.yaml` | 42 | not recorded | Colab, Tesla T4 | 426 s (426.3), 187 steps, 1 epoch | Severity macro-F1 0.285 natural, 0.362 balanced; ATT&CK exact 0.113; mean training loss 1.0601 | `results/abl_r16_n1000.json`, `results/ablations/train_abl_r16_n1000.json` | Done |
| abl_cna16 | `configs/ablations/abl_cna16.yaml` | 42 | not recorded | Colab, Tesla T4 | 545 s (544.8), 225 steps, 1 epoch | Severity macro-F1 0.334 natural, 0.421 balanced; ATT&CK exact 0.109 (1,600 severity examples); mean training loss 1.0117 | `results/abl_cna16.json`, `results/ablations/train_abl_cna16.json` | Done |
| abl_cna50 | `configs/ablations/abl_cna50.yaml` | 42 | not recorded | Colab, Tesla T4 | 530 s (530.4), 225 steps, 1 epoch | Severity macro-F1 0.303 natural, 0.405 balanced; ATT&CK exact 0.113 (1,600 severity examples); mean training loss 0.9728 | `results/abl_cna50.json`, `results/ablations/train_abl_cna50.json` | Done |
| abl_natural_mix (optional, not in the plan) | `configs/optional/abl_natural_mix.yaml` | 42 | not recorded | Colab, Tesla T4 | 862 s (861.9), 371 steps, 1 epoch | Severity macro-F1 0.421 natural, 0.362 balanced; MEDIUM answered 615 times for 510 true; ATT&CK exact 0.155 (4,000 severity examples with the natural class mix); mean training loss 0.7532 | `results/abl_natural_mix.json`, `results/ablations/train_abl_natural_mix.json` (first run, 11 Dec; a second run of 12 Dec, 847.2 s, natural macro-F1 0.422, was not imported) | Done |
| abl_r16_n1000_seed43 (optional seed check, not in the plan) | `configs/optional/abl_r16_n1000_seed43.yaml` | 43 | not recorded | Colab, Tesla T4 | 426 s (426.3), 187 steps, 1 epoch | Severity macro-F1 0.245 natural, 0.362 balanced; ATT&CK exact 0.133; mean training loss 1.0636 | `results/abl_r16_n1000_seed43.json`, `results/ablations/train_abl_r16_n1000_seed43.json` | Done |
| abl_r16_n1000_seed44 (optional seed check, not in the plan) | `configs/optional/abl_r16_n1000_seed44.yaml` | 44 | not recorded | Colab, Tesla T4 | 433 s (432.8), 187 steps, 1 epoch | Severity macro-F1 0.334 natural, 0.379 balanced; ATT&CK exact 0.108; mean training loss 1.0819 | `results/abl_r16_n1000_seed44.json`, `results/ablations/train_abl_r16_n1000_seed44.json` | Done |
| posthoc_correction (post-hoc, not part of the main results) | `src/posthoc_correction.py` | 42 (bootstrap) | Pending | Pending (CPU) | Pending | Pending | `results/posthoc_correction.json` | Planned |

## Tier 3

| Run | Status |
|---|---|
| Preference tuning (DPO) | Not planned. See the recommendation in [roadmap-advanced.md](roadmap-advanced.md#tier-3-preference-tuning-dpo---recommendation-skip). |
