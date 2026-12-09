# Evaluation protocol

This page fixes how every model and baseline is tested, so that two numbers can be compared. If a setting here changes, results from before and after the change must not be compared.

Home: [README](../README.md) | Docs index: [README](README.md) | Run sheet: [run-sheet.md](run-sheet.md)

> Update rule: when `src/evaluate.py` or the settings change, change this page and add a journal entry in the same commit.

## 1. Test files

| File | Examples | What it is |
|---|---|---|
| `data/processed/severity_test.jsonl` | 1,000 | CVEs published in 2025, natural class mix, random sample of the test split |
| `data/processed/severity_test_balanced.jsonl` | 600 | Same split, 150 examples per class (CRITICAL, HIGH, MEDIUM, LOW) |
| `data/processed/attack_test.jsonl` | 1,642 | ATT&CK "uses" examples of groups and software that are not in train |

Counts are from `data/processed/stats_cve.json` and `stats_attack.json`. Validation files (`severity_val.jsonl`, `attack_val.jsonl`) are for choices during development. The test files are not used to tune anything. The severity test files hold a `meta` field (CVE id and label source) next to the chat `messages`.

All test CVEs are from 2025 only (time-based split). Results say nothing about CVEs from other years.

## 2. What the model sees

- The system and user messages of the test line, as written in the file. The assistant message is the gold answer and is never shown.
- The model's own chat template is applied (`apply_chat_template`, with the generation prompt added).
- Prompts longer than 2,048 tokens are cut from the left (the end of the prompt is kept).
- **Zero-shot:** nothing else.
- **Few-shot:** 4 worked examples (user and assistant messages) are inserted before the question, taken only from the TRAIN files. For severity they are spread over the four classes. For ATT&CK they are random. The seed fixes the choice.
- **Fine-tuned:** the base model plus the LoRA adapter. The script stops if the adapter was trained on another base model.

## 3. Decoding and loading settings (the same for every compared run)

| Setting | Value |
|---|---|
| Decoding | Greedy (`do_sample=False`), no sampling |
| `max_new_tokens` | 32 (8 for the ARC-Easy forgetting check) |
| Batch size | 8 |
| Seed | 42 (also for the choice of examples with `--max-samples`, few-shot examples, fake CVE ids, bootstrap) |
| Loading | 4-bit NF4 with double quantization (default of `evaluate.py`) |
| Compute precision | fp16 on a GPU with compute capability below 8 (Colab T4), bf16 from 8 up |
| Padding | Left (needed for generation) |

`--max-samples` takes a seeded random subset of EVERY test file. A run with `--max-samples` is a quick test and is not a final result.

The Colab notebooks pass the same arguments to every evaluation through one variable (`EVAL_ARGS`), and `run_ablations.py` uses the same values.

## 4. Parsing rules

- **Severity:** the first whole word `CRITICAL`, `HIGH`, `MEDIUM` or `LOW` in the output, in any letter case. The output `Severity: **High**.` is read as `HIGH`.
- **ATT&CK:** the first technique id: `T` and four digits, optionally followed by a dot and three digits (`T1566` or `T1566.001`).
- An output without a match is **unparseable**. It counts as wrong in every metric, and it is counted and reported separately.
- If more than half of the outputs of one test file are unparseable, `evaluate.py` prints 3 raw outputs.

## 5. Metrics

| Metric | Definition |
|---|---|
| Accuracy | Right answers divided by all examples (unparseable counts as wrong). Also given on the parseable outputs only. |
| Macro-F1 | Mean of the F1 of each class that occurs in the gold labels. Unparseable counts as wrong. |
| Per-class precision, recall, F1 | In the results JSON for every class. |
| Confusion matrix | Gold classes in rows, predicted classes and an `UNPARSEABLE` column in columns. A PNG per test file. |
| NVD and CNA groups | Every severity metric is reported for all samples, for `cvss_source = nvd` and for `cvss_source = cna`, each with its sample count `n`. |
| ATT&CK exact match | The predicted id equals the gold id. |
| ATT&CK parent match | Same parent technique (`T1566` for `T1566.001`). |
| Ids not in our data | Predicted ids that appear in none of the ATT&CK files of this project (may include real techniques that are not in the data). |
| Hallucination check | 50 made-up CVE ids (years 2090 to 2099, seeded) are asked with the severity task prompt. A severity word in the answer counts as "gave a severity". Answers that look like a refusal are counted separately. Lower is better. |

Macro-F1 is used next to accuracy because the classes are uneven (LOW is about 2% of the cleaned CVEs). On the natural test file a model that never answers LOW can still look good on accuracy.

## 6. Baselines (no language model)

| Baseline | Definition |
|---|---|
| Always MEDIUM | Every example gets `MEDIUM`. |
| Majority of the natural validation file | Every example gets the most frequent label of `severity_val.jsonl` (the train file is class-balanced, so "most frequent" is meaningless there). |
| TF-IDF + logistic regression | Word 1 to 2-grams, `min_df=2`, 200,000 features at most, sublinear tf, fitted on the train file only. Logistic regression with balanced class weights, `max_iter=1000`, seed 42. Evaluated on both severity test files with the NVD/CNA split. |

A model must beat these on the same test file to show it learned something.

## 7. Confidence intervals and significance

Done by `src/significance.py` on two predictions files that cover the same CVE ids:

- Paired bootstrap: 1,000 resamples with replacement, seed 42, the same resampled examples for both runs. 95% interval = 2.5th to 97.5th percentile. Given for each run and for the difference.
- McNemar exact test on accuracy, two-sided, on the examples where exactly one run is right.
- A difference is called clear only if its 95% interval does not contain 0. Otherwise it is "no clear difference".
- One training run, one seed. The interval measures test-set noise, not training-seed noise.

## 8. Calibration

`evaluate.py --save-label-probs` reads the probability of the first token of each of the four labels at the answer position and rescales the four numbers to add up to 1. The confidence of an answer is the probability of the label that was answered. `src/calibration.py` computes the expected calibration error (ECE) with 10 equal-width bins and draws a reliability chart. Limits: the first token only, unparseable outputs are left out and counted, ECE is noisy on small files.

## 9. The fairness rule

Two runs may be compared only if ALL of these are equal: test file, seed, `max_new_tokens`, batch size, 4-bit loading and compute precision, prompt format, and the parsing rules above. Fine-tuned and base runs use the same settings; the only difference is the adapter (and the few-shot examples in few-shot mode).

Not allowed: changing a setting after seeing test results, picking the best of several runs on the test set without saying so, mixing a smoke or `--max_steps` result with real results, comparing runs that used different `--max-samples`.

## 10. Where the results go

| Output | File |
|---|---|
| Metrics of a run | `results/<run name>.json` |
| Every answer of a run | `results/<run name>_predictions.jsonl` |
| Confusion matrices | `results/<run name>_<test file>_confusion.png` |
| Baselines | `results/baseline_majority.json`, `results/baseline_tfidf.json`, `results/baseline_tfidf_predictions.jsonl` |
| Test of significance | `results/significance_<name>.json` |
| Every reported number with its source | `docs/results-ledger.md` (written by `src/collect_results.py`) |

Smoke tests and `--max_steps` tests write to `results/smoke/` and are never results.

### CVE ids in the predictions files

Every severity line of a predictions file must hold the CVE id of its example (`"id"`), next to the gold label, the parsed answer and the raw output. `src/evaluate.py` saves it since the commit "save CVE ids, baseline predictions and optional label probabilities". The ids are what lets `src/significance.py` pair two runs on the same example, and `src/make_error_sample.py` look up the description.

The predictions of the main evaluation (`results/zeroshot_05b_predictions.jsonl`, `fewshot_05b_predictions.jsonl`, `finetuned_05b_predictions.jsonl`) were made before the id was saved. They have **no ids** (1,600 severity lines per run, none with an id), so they cannot be used for paired tests. Their scores in the results JSON are valid. The re-runs for the paired checks (cells 1.2 and 1.2b of `notebooks/colab_experiments.ipynb`) saved the ids for all 1,600 severity answers per model and reproduced the main scores exactly: `results/finetuned_05b_probs_predictions.jsonl`, `results/zeroshot_05b_ids_predictions.jsonl`, `results/fewshot_05b_ids_predictions.jsonl`. The ATT&CK test file has no CVE ids, so ATT&CK answers have no id and are compared by position if needed.
