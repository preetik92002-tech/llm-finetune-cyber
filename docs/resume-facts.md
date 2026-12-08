# Resume facts

Every number that may be quoted, with the file it comes from. This file is generated:
`python src/collect_results.py --write docs/resume-facts.md`. Do not edit it by hand.

- **Done**: the source file exists and holds the value.
- **Planned**: the file does not exist yet. The value is Pending and must not be quoted.
- A smoke test or a `--max_steps` test (files in `results/smoke/`) is never a source here.

23 of 62 facts are Done.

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
| Training | Main run: final training loss | Pending | `results/train_qlora_05b.json (file not found)` | Planned |
| Training | Main run: training time in seconds | Pending | `results/train_qlora_05b.json (file not found)` | Planned |
| Model evaluation | zero-shot base: severity macro-F1, natural test, all labels | Pending | `results/zeroshot_05b.json (file not found)` | Planned |
| Model evaluation | zero-shot base: severity macro-F1, natural test, NVD labels | Pending | `results/zeroshot_05b.json (file not found)` | Planned |
| Model evaluation | zero-shot base: severity macro-F1, natural test, CNA labels | Pending | `results/zeroshot_05b.json (file not found)` | Planned |
| Model evaluation | zero-shot base: severity macro-F1, balanced test, all labels | Pending | `results/zeroshot_05b.json (file not found)` | Planned |
| Model evaluation | zero-shot base: ATT&CK exact-match accuracy | Pending | `results/zeroshot_05b.json (file not found)` | Planned |
| Model evaluation | zero-shot base: share of made-up CVE ids answered with a severity | Pending | `results/zeroshot_05b.json (file not found)` | Planned |
| Model evaluation | few-shot base: severity macro-F1, natural test, all labels | Pending | `results/fewshot_05b.json (file not found)` | Planned |
| Model evaluation | few-shot base: severity macro-F1, natural test, NVD labels | Pending | `results/fewshot_05b.json (file not found)` | Planned |
| Model evaluation | few-shot base: severity macro-F1, natural test, CNA labels | Pending | `results/fewshot_05b.json (file not found)` | Planned |
| Model evaluation | few-shot base: severity macro-F1, balanced test, all labels | Pending | `results/fewshot_05b.json (file not found)` | Planned |
| Model evaluation | few-shot base: ATT&CK exact-match accuracy | Pending | `results/fewshot_05b.json (file not found)` | Planned |
| Model evaluation | few-shot base: share of made-up CVE ids answered with a severity | Pending | `results/fewshot_05b.json (file not found)` | Planned |
| Model evaluation | fine-tuned: severity macro-F1, natural test, all labels | Pending | `results/finetuned_05b.json (file not found)` | Planned |
| Model evaluation | fine-tuned: severity macro-F1, natural test, NVD labels | Pending | `results/finetuned_05b.json (file not found)` | Planned |
| Model evaluation | fine-tuned: severity macro-F1, natural test, CNA labels | Pending | `results/finetuned_05b.json (file not found)` | Planned |
| Model evaluation | fine-tuned: severity macro-F1, balanced test, all labels | Pending | `results/finetuned_05b.json (file not found)` | Planned |
| Model evaluation | fine-tuned: ATT&CK exact-match accuracy | Pending | `results/finetuned_05b.json (file not found)` | Planned |
| Model evaluation | fine-tuned: share of made-up CVE ids answered with a severity | Pending | `results/finetuned_05b.json (file not found)` | Planned |
| Tier 1 | Fine-tuned minus TF-IDF, macro-F1 difference, natural test (paired bootstrap) | Pending | `results/significance_finetuned_vs_tfidf.json (file not found)` | Planned |
| Tier 1 |   95% interval of that difference, lower end | Pending | `results/significance_finetuned_vs_tfidf.json (file not found)` | Planned |
| Tier 1 |   95% interval of that difference, upper end | Pending | `results/significance_finetuned_vs_tfidf.json (file not found)` | Planned |
| Tier 1 | McNemar exact p value on accuracy, natural test | Pending | `results/significance_finetuned_vs_tfidf.json (file not found)` | Planned |
| Tier 1 | Adapter size on disk (MB) | Pending | `results/merge_check.json (file not found)` | Planned |
| Tier 1 | Trainable parameters (percent of the fp16 base) | Pending | `results/merge_check.json (file not found)` | Planned |
| Tier 1 | Merged vs adapter-only: identical labels | Pending | `results/merge_check.json (file not found)` | Planned |
| Tier 1 | 4-bit inference: macro-F1 / peak GPU memory MB / tokens per second | Pending | `results/precision_compare.json (file not found)` | Planned |
| Tier 1 | fp16 inference: macro-F1 / peak GPU memory MB / tokens per second | Pending | `results/precision_compare.json (file not found)` | Planned |
| Tier 1 | ARC-Easy accuracy (300 questions): base model | Pending | `results/forgetting_arc_easy.json (file not found)` | Planned |
| Tier 1 | ARC-Easy accuracy (300 questions): fine-tuned model | Pending | `results/forgetting_arc_easy.json (file not found)` | Planned |
| Tier 1 | Expected calibration error, natural test | Pending | `results/calibration_finetuned_05b.json (file not found)` | Planned |
| Tier 2 | Ablation abl_r8_n4000: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_r8_n4000.json (file not found)` | Planned |
| Tier 2 | Ablation abl_r16_n4000: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_r16_n4000.json (file not found)` | Planned |
| Tier 2 | Ablation abl_r32_n4000: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_r32_n4000.json (file not found)` | Planned |
| Tier 2 | Ablation abl_r16_n2000: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_r16_n2000.json (file not found)` | Planned |
| Tier 2 | Ablation abl_r16_n1000: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_r16_n1000.json (file not found)` | Planned |
| Tier 2 | Ablation abl_cna16: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_cna16.json (file not found)` | Planned |
| Tier 2 | Ablation abl_cna50: severity macro-F1, natural test (all / NVD / CNA) | Pending | `results/abl_cna50.json (file not found)` | Planned |
