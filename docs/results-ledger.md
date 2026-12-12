# Results ledger

Every reported number of the project, with the file it comes from. This file is generated:
`python src/collect_results.py --write docs/results-ledger.md`. Do not edit it by hand.

- **Done**: the source file exists and holds the value.
- **Planned**: the file does not exist yet. The value is Pending and must not be reported as a result.
- **Draft**: the value exists but is a draft that the author must still review.
- A smoke test or a `--max_steps` test (files in `results/smoke/`) is never a source here.
- Tier 2 rows: every ablation has 1 epoch and one seed (42), so a small difference between two runs may be noise. What each ablation tests: see [stage 08](stage-08-ablations/README.md#results-and-metrics).

128 of 133 facts are Done.

| Group | Fact | Value | Source file | Status |
|---|---|---|---|---|
| Data | CVEs read from the raw NVD files (2022 to 2025) | 148,056 | `data/processed/stats_clean.json` | Done |
| Data | Clean CVE records (after all filters) | 138,872 | `data/processed/stats_clean.json` | Done |
| Data | CVE records after exact and near-duplicate removal | 122,752 | `data/processed/stats_cve.json` | Done |
| Data | Severity examples, train file | 7,343 | `data/processed/stats_cve.json` | Done |
| Data | Severity examples, validation file | 1,000 | `data/processed/stats_cve.json` | Done |
| Data | Severity examples, natural test file | 1,000 | `data/processed/stats_cve.json` | Done |
| Data | Severity examples, balanced test file | 600 | `data/processed/stats_cve.json` | Done |
| Data | CNA share of the final train file (computed from the label-source counts) | 16.0% | `data/processed/stats_cve.json` | Done |
| Data | CNA share of the natural test file (computed from the label-source counts) | 62.1% | `data/processed/stats_cve.json` | Done |
| Data | ATT&CK usable examples | 16,423 | `data/processed/stats_attack.json` | Done |
| Data | ATT&CK examples, train split | 13,139 | `data/processed/stats_attack.json` | Done |
| Data | ATT&CK examples, val split | 1,642 | `data/processed/stats_attack.json` | Done |
| Data | ATT&CK examples, test split | 1,642 | `data/processed/stats_attack.json` | Done |
| Baselines | TF-IDF + logistic regression, macro-F1, natural test, all labels | 0.448 | `results/baseline_tfidf.json` | Done |
| Baselines | TF-IDF + logistic regression, macro-F1, natural test, NVD labels | 0.493 | `results/baseline_tfidf.json` | Done |
| Baselines | TF-IDF + logistic regression, macro-F1, natural test, CNA labels | 0.397 | `results/baseline_tfidf.json` | Done |
| Baselines | TF-IDF + logistic regression, accuracy, natural test | 0.535 | `results/baseline_tfidf.json` | Done |
| Baselines | Always-MEDIUM baseline, macro-F1, natural test | 0.169 | `results/baseline_majority.json` | Done |
| Baselines | TF-IDF + logistic regression, macro-F1, balanced test, all labels | 0.549 | `results/baseline_tfidf.json` | Done |
| Baselines | TF-IDF + logistic regression, macro-F1, balanced test, NVD labels | 0.638 | `results/baseline_tfidf.json` | Done |
| Baselines | TF-IDF + logistic regression, macro-F1, balanced test, CNA labels | 0.490 | `results/baseline_tfidf.json` | Done |
| Baselines | TF-IDF + logistic regression, accuracy, balanced test | 0.552 | `results/baseline_tfidf.json` | Done |
| Baselines | Always-MEDIUM baseline, macro-F1, balanced test | 0.100 | `results/baseline_majority.json` | Done |
| Training | Main run: mean training loss (value from the text log) | 0.5353 | `results/train_qlora_05b_summary.json` | Done |
| Training | Main run: training time in seconds (value from the text log) | 1,746 | `results/train_qlora_05b_summary.json` | Done |
| Training | Main run: optimizer steps (the plan said 750; cause of the difference unconfirmed) | 744 | `results/train_qlora_05b_summary.json` | Done |
| Training | Main run: examples (severity + ATT&CK) | 4,000 + 2,000 | `results/train_qlora_05b_summary.json` | Done |
| Training | Main run: examples longer than 512 tokens | 50 of 6,000 | `results/train_qlora_05b_summary.json` | Done |
| Model evaluation | zero-shot base: severity macro-F1, natural test, all labels | 0.057 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: severity macro-F1, natural test, NVD labels | 0.079 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: severity macro-F1, natural test, CNA labels | 0.042 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: severity macro-F1, balanced test, all labels | 0.104 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: severity accuracy, natural test, all labels | 0.127 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: ATT&CK exact-match accuracy | 0.000 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: ATT&CK parent-technique accuracy | 0.000 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: ATT&CK unparseable outputs (of 1,642) | 1,642 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: ATT&CK predicted ids not in our data | 0 | `results/zeroshot_05b.json` | Done |
| Model evaluation | zero-shot base: made-up CVE ids answered with a severity | 50 of 50 | `results/zeroshot_05b.json` | Done |
| Model evaluation | few-shot base: severity macro-F1, natural test, all labels | 0.250 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: severity macro-F1, natural test, NVD labels | 0.295 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: severity macro-F1, natural test, CNA labels | 0.181 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: severity macro-F1, balanced test, all labels | 0.277 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: severity accuracy, natural test, all labels | 0.418 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: ATT&CK exact-match accuracy | 0.000 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: ATT&CK parent-technique accuracy | 0.000 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: ATT&CK unparseable outputs (of 1,642) | 17 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: ATT&CK predicted ids not in our data | 1,617 | `results/fewshot_05b.json` | Done |
| Model evaluation | few-shot base: made-up CVE ids answered with a severity | 50 of 50 | `results/fewshot_05b.json` | Done |
| Model evaluation | fine-tuned: severity macro-F1, natural test, all labels | 0.400 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: severity macro-F1, natural test, NVD labels | 0.427 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: severity macro-F1, natural test, CNA labels | 0.376 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: severity macro-F1, balanced test, all labels | 0.485 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: severity accuracy, natural test, all labels | 0.448 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: ATT&CK exact-match accuracy | 0.421 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: ATT&CK parent-technique accuracy | 0.572 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: ATT&CK unparseable outputs (of 1,642) | 0 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: ATT&CK predicted ids not in our data | 45 | `results/finetuned_05b.json` | Done |
| Model evaluation | fine-tuned: made-up CVE ids answered with a severity | 50 of 50 | `results/finetuned_05b.json` | Done |
| Model evaluation | Fine-tuned: macro-F1 on NVD labels minus CNA labels, natural test (computed) | 0.051 | `results/finetuned_05b.json` | Done |
| Baselines | TF-IDF: macro-F1 on NVD labels minus CNA labels, natural test (computed) | 0.096 | `results/baseline_tfidf.json` | Done |
| Model evaluation | Fine-tuned: macro-F1 on NVD labels minus CNA labels, balanced test (computed) | 0.066 | `results/finetuned_05b.json` | Done |
| Baselines | TF-IDF: macro-F1 on NVD labels minus CNA labels, balanced test (computed) | 0.148 | `results/baseline_tfidf.json` | Done |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], natural test, all labels | -0.047 [-0.076, -0.018] | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), natural test, all labels | 3.7e-08 (81 / 168) | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], natural test, NVD labels | -0.066 [-0.111, -0.020] | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), natural test, NVD labels | 9.7e-08 (32 / 91) | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], natural test, CNA labels | -0.021 [-0.063, 0.016] | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), natural test, CNA labels | 0.016 (49 / 77) | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], balanced test, all labels | -0.064 [-0.100, -0.027] | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), balanced test, all labels | 0.00053 (47 / 88) | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], balanced test, NVD labels | -0.118 [-0.190, -0.042] | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), balanced test, NVD labels | 0.0005 (17 / 45) | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference [95% interval], balanced test, CNA labels | -0.036 [-0.080, 0.007] | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | McNemar exact p value on accuracy (fine-tuned right / TF-IDF right), balanced test, CNA labels | 0.16 (30 / 43) | `results/significance_finetuned_vs_tfidf.json` | Done |
| Tier 1 | Adapter folder on disk, all files (MB; contents not checked) | 244.0 | `results/merge_check.json` | Done |
| Tier 1 | Trainable parameters, percent of base + adapter (merge check) | 1.75 | `results/merge_check.json` | Done |
| Tier 1 | Merged against adapter-only: identical labels | 196 of 200 | `results/merge_check.json` | Done |
| Tier 1 | Merged against adapter-only: accuracy (adapter / merged) | 0.455 / 0.435 | `results/merge_check.json` | Done |
| Tier 1 | 4-bit inference, 300 examples: accuracy / macro-F1 / peak GPU memory MB / tokens per second | 0.453 / 0.396 / 1874 / 20.1 | `results/precision_compare.json` | Done |
| Tier 1 | fp16 inference, 300 examples: accuracy / macro-F1 / peak GPU memory MB / tokens per second | 0.440 / 0.393 / 2404 / 22.5 | `results/precision_compare.json` | Done |
| Tier 1 | 4-bit and fp16: identical outputs | 250 of 300 | `results/precision_compare.json` | Done |
| Tier 1 | ARC-Easy accuracy (300 questions): base model | 0.640 | `results/forgetting_arc_easy.json` | Done |
| Tier 1 | ARC-Easy accuracy (300 questions): fine-tuned model | 0.637 | `results/forgetting_arc_easy.json` | Done |
| Tier 1 | ARC-Easy McNemar exact p value | 1.000 | `results/forgetting_arc_easy.json` | Done |
| Tier 1 | Expected calibration error (10 bins), natural test | 0.141 | `results/calibration_finetuned_05b.json` | Done |
| Tier 1 | Mean confidence / accuracy of the readable answers, natural test | 0.590 / 0.449 | `results/calibration_finetuned_05b.json` | Done |
| Tier 1 | Expected calibration error (10 bins), balanced test | 0.119 | `results/calibration_finetuned_05b.json` | Done |
| Tier 1 | Mean confidence / accuracy of the readable answers, balanced test | 0.603 / 0.484 | `results/calibration_finetuned_05b.json` | Done |
| Tier 1 | Error analysis, 30 sampled mistakes: DRAFT category counts, not reviewed by the author | adjacent 11, text_too_vague 8, far 4, other 4, cna_style 3 | `results/error_analysis_finetuned_05b_severity_test_draft.csv` | Draft |
| Tier 2 | Ablation abl_r8_n4000 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.381 / 0.397 / 0.352 | `results/abl_r8_n4000.json` | Done |
| Tier 2 | Ablation abl_r8_n4000 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.480 / 0.523 / 0.422 | `results/abl_r8_n4000.json` | Done |
| Tier 2 | Ablation abl_r8_n4000 (1 epoch): ATT&CK exact / parent | 0.066 / 0.247 | `results/abl_r8_n4000.json` | Done |
| Tier 2 | Ablation abl_r8_n4000 (1 epoch): training time in seconds / mean training loss / optimizer steps | 872 / 0.8251 / 372 | `results/ablations/train_abl_r8_n4000.json` | Done |
| Tier 2 | Ablation abl_r16_n4000 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.383 / 0.394 / 0.356 | `results/abl_r16_n4000.json` | Done |
| Tier 2 | Ablation abl_r16_n4000 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.466 / 0.503 / 0.417 | `results/abl_r16_n4000.json` | Done |
| Tier 2 | Ablation abl_r16_n4000 (1 epoch): ATT&CK exact / parent | 0.176 / 0.370 | `results/abl_r16_n4000.json` | Done |
| Tier 2 | Ablation abl_r16_n4000 (1 epoch): training time in seconds / mean training loss / optimizer steps | 857 / 0.7638 / 372 | `results/ablations/train_abl_r16_n4000.json` | Done |
| Tier 2 | Ablation abl_r32_n4000 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.375 / 0.392 / 0.349 | `results/abl_r32_n4000.json` | Done |
| Tier 2 | Ablation abl_r32_n4000 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.473 / 0.504 / 0.432 | `results/abl_r32_n4000.json` | Done |
| Tier 2 | Ablation abl_r32_n4000 (1 epoch): ATT&CK exact / parent | 0.270 / 0.448 | `results/abl_r32_n4000.json` | Done |
| Tier 2 | Ablation abl_r32_n4000 (1 epoch): training time in seconds / mean training loss / optimizer steps | 881 / 0.7153 / 372 | `results/ablations/train_abl_r32_n4000.json` | Done |
| Tier 2 | Ablation abl_r16_n2000 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.381 / 0.425 / 0.334 | `results/abl_r16_n2000.json` | Done |
| Tier 2 | Ablation abl_r16_n2000 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.458 / 0.515 / 0.400 | `results/abl_r16_n2000.json` | Done |
| Tier 2 | Ablation abl_r16_n2000 (1 epoch): ATT&CK exact / parent | 0.116 / 0.299 | `results/abl_r16_n2000.json` | Done |
| Tier 2 | Ablation abl_r16_n2000 (1 epoch): training time in seconds / mean training loss / optimizer steps | 593 / 0.9468 / 248 | `results/ablations/train_abl_r16_n2000.json` | Done |
| Tier 2 | Ablation abl_r16_n1000 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.285 / 0.297 / 0.266 | `results/abl_r16_n1000.json` | Done |
| Tier 2 | Ablation abl_r16_n1000 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.362 / 0.383 / 0.325 | `results/abl_r16_n1000.json` | Done |
| Tier 2 | Ablation abl_r16_n1000 (1 epoch): ATT&CK exact / parent | 0.113 / 0.310 | `results/abl_r16_n1000.json` | Done |
| Tier 2 | Ablation abl_r16_n1000 (1 epoch): training time in seconds / mean training loss / optimizer steps | 426 / 1.0601 / 187 | `results/ablations/train_abl_r16_n1000.json` | Done |
| Tier 2 | Ablation abl_cna16 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.334 / 0.383 / 0.287 | `results/abl_cna16.json` | Done |
| Tier 2 | Ablation abl_cna16 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.421 / 0.418 / 0.390 | `results/abl_cna16.json` | Done |
| Tier 2 | Ablation abl_cna16 (1 epoch): ATT&CK exact / parent | 0.109 / 0.282 | `results/abl_cna16.json` | Done |
| Tier 2 | Ablation abl_cna16 (1 epoch): training time in seconds / mean training loss / optimizer steps | 545 / 1.0117 / 225 | `results/ablations/train_abl_cna16.json` | Done |
| Tier 2 | Ablation abl_cna50 (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.303 / 0.360 / 0.262 | `results/abl_cna50.json` | Done |
| Tier 2 | Ablation abl_cna50 (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.405 / 0.454 / 0.365 | `results/abl_cna50.json` | Done |
| Tier 2 | Ablation abl_cna50 (1 epoch): ATT&CK exact / parent | 0.113 / 0.290 | `results/abl_cna50.json` | Done |
| Tier 2 | Ablation abl_cna50 (1 epoch): training time in seconds / mean training loss / optimizer steps | 530 / 0.9728 / 225 | `results/ablations/train_abl_cna50.json` | Done |
| Tier 2 (optional, not in the plan) | abl_natural_mix (1 epoch): severity macro-F1, natural test (all / NVD / CNA) | 0.421 / 0.465 / 0.355 | `results/abl_natural_mix.json` | Done |
| Tier 2 (optional, not in the plan) | abl_natural_mix (1 epoch): severity macro-F1, balanced test (all / NVD / CNA) | 0.362 / 0.429 / 0.287 | `results/abl_natural_mix.json` | Done |
| Tier 2 (optional, not in the plan) | abl_natural_mix (1 epoch): ATT&CK exact / parent | 0.155 / 0.322 | `results/abl_natural_mix.json` | Done |
| Tier 2 (optional, not in the plan) | abl_natural_mix (1 epoch): training time in seconds / mean training loss / optimizer steps | 862 / 0.7532 / 371 | `results/ablations/train_abl_natural_mix.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 43: severity macro-F1, natural test (all / NVD / CNA) | 0.245 / 0.282 / 0.215 | `results/abl_r16_n1000_seed43.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 43: severity macro-F1, balanced test (all) | 0.362 | `results/abl_r16_n1000_seed43.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 43: ATT&CK exact / parent | 0.133 / 0.289 | `results/abl_r16_n1000_seed43.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 43: training time in seconds / mean training loss / optimizer steps | 426 / 1.0636 / 187 | `results/ablations/train_abl_r16_n1000_seed43.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 44: severity macro-F1, natural test (all / NVD / CNA) | 0.334 / 0.380 / 0.293 | `results/abl_r16_n1000_seed44.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 44: severity macro-F1, balanced test (all) | 0.379 | `results/abl_r16_n1000_seed44.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 44: ATT&CK exact / parent | 0.108 / 0.299 | `results/abl_r16_n1000_seed44.json` | Done |
| Seed check (optional, not in the plan) | abl_r16_n1000, training seed 44: training time in seconds / mean training loss / optimizer steps | 433 / 1.0819 / 187 | `results/ablations/train_abl_r16_n1000_seed44.json` | Done |
| Post-hoc (not main results) | Post-hoc correction fitted on validation: macro-F1 on the natural test, stored answers / corrected | Pending | `results/posthoc_correction.json (file not found)` | Planned |
| Post-hoc (not main results) | Post-hoc correction fitted on validation: ECE on the natural test, stored answers / corrected | Pending | `results/posthoc_correction.json (file not found)` | Planned |
| Post-hoc (not main results) | Post-hoc correction fitted on validation: macro-F1 on the balanced test, stored answers / corrected | Pending | `results/posthoc_correction.json (file not found)` | Planned |
| Post-hoc (not main results) | Post-hoc correction fitted on validation: ECE on the balanced test, stored answers / corrected | Pending | `results/posthoc_correction.json (file not found)` | Planned |
