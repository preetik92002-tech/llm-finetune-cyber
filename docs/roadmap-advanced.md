# Advanced roadmap: experiments beyond one fine-tuning run

This page plans the experiments that come after the main run. **Nothing on this page has been run.** Every experiment is "Planned" until a real result file exists. Results go to `results/`, never into this page. A result may only be reported after the experiment has run and its number is Done in the [results ledger](results-ledger.md).

Home: [README](../README.md) | Docs index: [README](README.md) | Protocol: [evaluation-protocol.md](evaluation-protocol.md) | Run sheet: [run-sheet.md](run-sheet.md)

> Update rule: when an experiment runs, change its status here, add a row to [experiment-log.md](experiment-log.md) and an entry to [journal.md](journal.md).

## Status

| Experiment | Status | Result |
|---|---|---|
| T1.1 Intervals and paired test against TF-IDF | Done | Lower on macro-F1 in all six groups; interval excludes 0 except for CNA labels ([stage 07](stage-07-evaluation/README.md#tier-1-checks-done-except-the-manual-error-sorting)) |
| T1.2 Per-class F1, confusion matrices, error analysis | Per-class F1 and matrices done; 30-mistake sample written; manual sorting Pending | The sorting should include the 43 balanced LOW examples answered as HIGH or CRITICAL |
| T1.3 Merge the adapter | Done | 196 of 200 identical (98.0%, the proposed threshold) |
| T1.4 4-bit against fp16 | Done | Macro-F1 0.396 against 0.393; 1,874 MB against 2,404 MB |
| T1.5 Forgetting check (ARC-Easy) | Done | 0.640 against 0.637, p = 1.0 |
| T1.6 Calibration | Done | ECE 0.141 natural, 0.119 balanced; overconfident |
| T2.1 Rank | 1 of 3 runs (rank 16) | |
| T2.2 Data size | 1 of 3 runs (4,000) | |
| T2.3 Label source | Planned | |

## How to read each entry

- **Hypothesis:** what is expected, written before the run.
- **Command or config:** what to run. All of it lives in `notebooks/colab_experiments.ipynb`.
- **Metric:** what is measured.
- **Cost on a free Colab T4:** "unknown until measured" unless it can be calculated. Plan about one or two experiments per 2-hour session.
- **Acceptance check:** what must be true for the result to count.
- **What it teaches:** the fine-tuning or evaluation idea that the experiment makes concrete.
- **What the result would show:** the sentence that the result file would then support. Before the run it may not be written as a result.

## Order of work

1. Main run and main evaluation first (`notebooks/colab_main_run.ipynb`). Everything below needs the adapter and its predictions.
2. Tier 1 (checks of the finished model, mostly evaluation).
3. Tier 2 (more training runs), only if time allows.
4. Tier 3 is only a recommendation.

Shared settings: seed 42, greedy decoding, `max_new_tokens` 32, batch size 8, 4-bit loading, test files as in the [protocol](evaluation-protocol.md).

## Tier 1: cheap checks of the finished model

### T1.1 Confidence intervals and a paired test against TF-IDF

| | |
|---|---|
| Hypothesis | None in advance. In the main run the fine-tuned model scored below TF-IDF (macro-F1 0.400 against 0.448 on the natural file, 0.485 against 0.549 on the balanced file). This check measures whether that gap is larger than the noise of the test files. |
| Needs | Answers with CVE ids for the fine-tuned model. The main evaluation has none, so cell 1.2 of the experiments notebook must run first. The TF-IDF predictions already have ids. |
| Command | `python src/significance.py --a results/finetuned_05b_probs_predictions.jsonl --b results/baseline_tfidf_predictions.jsonl --name finetuned_vs_tfidf` (CPU) |
| Metric | Accuracy and macro-F1 of both with bootstrap 95% intervals (1,000 resamples, seed 42), the difference with its interval, McNemar exact p value. For all, NVD-only and CNA-only samples, on both severity test files. |
| Cost | CPU only, unknown until measured. |
| Acceptance | Both predictions files have CVE ids and cover the same examples. The numbers of the point estimates equal `results/finetuned_05b.json` and `results/baseline_tfidf.json`. |
| What it teaches | How much a score can move when the test set is a different sample (bootstrap), and how to compare two models on the same examples (paired test, McNemar). |
| What the result would show | "On the 2025 severity test set the fine-tuned model has macro-F1 X (95% interval a to b) against Y for a TF-IDF baseline." Say "TF-IDF is better" only if the interval of the difference excludes 0. Otherwise say "no clear difference". |

### T1.2 Per-class F1, confusion matrices and an error analysis

| | |
|---|---|
| Hypothesis | Most mistakes are one level away from the gold label (for example HIGH instead of CRITICAL), and LOW is the weakest class. |
| Command | `python src/summarize_results.py` for the tables. `python src/make_error_sample.py --predictions results/finetuned_05b_probs_predictions.jsonl --test-file severity_test --name finetuned_05b` for 30 sampled mistakes. Sort them by hand ([template](error-analysis-template.md)), then `--summarize <csv>`. |
| Metric | Per-class F1 on both test files, confusion matrices, count of the 30 mistakes per category. |
| Cost | Minutes of GPU for the answers (already made in the main evaluation), plus about an hour of manual sorting. Unknown until measured. |
| Acceptance | 30 mistakes sorted with the fixed categories, and the categories counted. |
| What it teaches | How to read a confusion matrix, and how to sort mistakes into kinds before guessing at a cause. |
| What the result would show | "A manual review of 30 sampled errors found N in category X" (state the sample size). Do not generalise from 30 examples. |

### T1.3 Merge the adapter and compare outputs

| | |
|---|---|
| Hypothesis | The merged model gives (nearly) the same labels as base plus adapter. |
| Command | `python src/merge_and_check.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter <adapter folder> --n 200` |
| Metric | Identical outputs and identical labels out of 200, accuracy of both, adapter size on disk, trainable parameters as a percent of the fp16 base. |
| Cost | Unknown until measured (two generation passes over 200 examples plus one model load). |
| Acceptance | Proposed: at least 98% identical labels. If lower, the differing examples are listed in the JSON and the claim is "merging changes N of 200 labels". The author may change the threshold before the run. |
| What it teaches | How a LoRA adapter relates to the base weights: it is a small add-on that can be folded into them, and how many parameters it really trains. |
| What the result would show | "The adapter is X MB (Y% of the parameters are trainable); merging it gives the same label in Z of 200 test examples." |

Note: the adapter was trained on a 4-bit base and is merged into an fp16 base. This is a normal step but not identical to the training setup.

### T1.4 Inference: 4-bit against fp16

| | |
|---|---|
| Hypothesis | fp16 needs more GPU memory than 4-bit and gives about the same accuracy. The speed difference is not predicted. |
| Command | `python src/compare_precision.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter <adapter folder> --n 300` |
| Metric | Accuracy and macro-F1, peak GPU memory (MB), generated tokens per second, on the same 300 examples. |
| Cost | Unknown until measured (two model loads and two passes). |
| Acceptance | Same examples and settings in both runs. Speed numbers are used only inside this one run, because they depend on the GPU state. |
| What it teaches | What 4-bit quantization costs and saves at inference time: memory, speed and accuracy, measured on the same examples. |
| What the result would show | "On a Tesla T4, 4-bit inference used X MB against Y MB for fp16, with macro-F1 A against B on 300 test examples." |

### T1.5 Forgetting check on ARC-Easy

| | |
|---|---|
| Hypothesis | The fine-tuned model answers general science questions about as well as the base model. A small model may still lose some ability. |
| Command | `python src/eval_forgetting.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter <adapter folder> --n 300` |
| Benchmark | ARC-Easy, test split, 300 questions chosen with seed 42 (dataset `allenai/ai2_arc`, licence CC BY-SA 4.0 according to its dataset card). Multiple choice with the options as letters, answer with the letter only. |
| Metric | Accuracy of base and fine-tuned on the same 300 questions, the change, McNemar exact p value. |
| Cost | Unknown until measured. |
| Acceptance | Same questions, same settings for both models. Unparseable answers are counted. |
| What it teaches | What catastrophic forgetting is, and how to check a fine-tuned model on a task it was not trained on. |
| What the result would show | "On 300 ARC-Easy questions accuracy went from X (base) to Y (fine-tuned)" with the p value. If the p value is large: "no clear change was detected", not "no forgetting". |

What is needed: internet access on Colab to download the dataset. No token. Nothing is stored in the repo.

### T1.6 Calibration

| | |
|---|---|
| Hypothesis | None. The model's confidence may be too high or too low. This is measured, not assumed. |
| Command | Evaluation with `--save-label-probs` (cell 1.2 of the experiments notebook), then `python src/calibration.py --predictions results/finetuned_05b_probs_predictions.jsonl --name finetuned_05b` |
| Metric | Expected calibration error (10 bins), mean confidence against accuracy, a reliability chart per test file. |
| Cost | One evaluation pass with a second forward pass per example: unknown until measured. |
| Acceptance | The accuracy used in the calibration equals the accuracy of the main evaluation on the parseable answers. |
| What it teaches | The difference between being right and being sure: confidence, calibration error and a reliability chart. |
| What the result would show | "Expected calibration error on the natural test file is X (confidence from the first label token)." Add the limits from the [protocol](evaluation-protocol.md#8-calibration). |

## Tier 2: more training runs (only if time allows)

All ablations use the same setup as the main run except the listed change, and **one epoch** (the main run has two). Each has its own config file in `configs/ablations/`, its own output folder and its own result file `results/abl_*.json`. They never overwrite the main run. Run them with `python src/run_ablations.py --only <names>`. One seed per run: differences smaller than the bootstrap interval are "no clear difference".

The cost of a run is unknown until measured. The planned optimizer steps are calculated from the config (examples divided by 16, one epoch): 375 for 4,000 severity examples, 250 for 2,000, 187 for 1,000, 225 for the label-source sets. They are not time measurements.

| Run | Config | Severity examples | LoRA rank | Planned steps |
|---|---|---|---|---|
| `abl_r8_n4000` | `configs/ablations/abl_r8_n4000.yaml` | about 4,000 | 8 | 375 |
| `abl_r16_n4000` | `configs/ablations/abl_r16_n4000.yaml` | about 4,000 | 16 | 375 |
| `abl_r32_n4000` | `configs/ablations/abl_r32_n4000.yaml` | about 4,000 | 32 | 375 |
| `abl_r16_n2000` | `configs/ablations/abl_r16_n2000.yaml` | about 2,000 | 16 | 250 |
| `abl_r16_n1000` | `configs/ablations/abl_r16_n1000.yaml` | about 1,000 | 16 | 187 |
| `abl_cna16` | `configs/ablations/abl_cna16.yaml` | 1,600 (16% CNA) | 16 | 225 |
| `abl_cna50` | `configs/ablations/abl_cna50.yaml` | 1,600 (50% CNA) | 16 | 225 |

All runs also use 2,000 ATT&CK training examples, as the main run does.

### T2.1 LoRA rank (8, 16, 32)

| | |
|---|---|
| Hypothesis | A larger rank can fit the data better, but the gain on a small data set may be small or none. |
| Runs | `abl_r8_n4000`, `abl_r16_n4000`, `abl_r32_n4000` (alpha is twice the rank in each) |
| Metric | Macro-F1 on the natural and the balanced test file (all, NVD, CNA), ATT&CK exact match. Differences between runs with `src/significance.py --a ... --b ...` on the predictions files. |
| Acceptance | The three runs differ only in rank. All finished with the same number of steps. |
| What it teaches | How adapter capacity (the rank) changes what the model can learn when everything else is fixed. |
| What the result would show | "Across ranks 8, 16 and 32 the macro-F1 ranged from X to Y" and whether the differences are clear. |

### T2.2 Training-data size (1,000, 2,000, 4,000)

| | |
|---|---|
| Hypothesis | More severity examples help, with smaller gains at the high end. |
| Runs | `abl_r16_n1000`, `abl_r16_n2000`, `abl_r16_n4000` (the last is shared with T2.1) |
| Metric | As in T2.1, plotted against the number of severity examples (`results/ablations.png`). |
| Acceptance | Each size has an equal number of examples per class (250, 500, 1,000 per class). |
| What it teaches | How the amount of training data changes the result, and why a few points are not a curve. |
| What the result would show | "Macro-F1 changed from X with 1,000 examples to Y with 4,000." Do not call it a scaling law from three points. |

### T2.3 Label source (16% against 50% CNA in training)

| | |
|---|---|
| Hypothesis | The test file is 62% CNA labels while the main training set has 16%. Training with more CNA labels may raise the CNA score. It may lower the NVD score. |
| Setup | `python src/make_label_source_sets.py` builds two sets of 1,600 examples (400 per class) from the train file. The groups are nested, so the two sets share most examples. Only the CNA share differs. |
| Runs | `abl_cna16`, `abl_cna50` |
| Metric | Macro-F1 for NVD-only and CNA-only test samples (natural test file), for each run. |
| Acceptance | Both sets have the same size and class balance (`data/processed/ablation/stats_label_source_sets.json`). |
| What it teaches | How the source of the labels can change what a model learns, and how to test that with a controlled change. |
| What the result would show | "With 50% CNA labels in training, macro-F1 on CNA-labelled test examples was X against Y with 16%." This is a small-data experiment (1,600 examples). It does not explain why the label source shifts. |

## Tier 3: preference tuning (DPO) - recommendation: skip

No script is written for this. The reasons:

1. **There is no preference signal.** DPO learns from pairs of answers where one is preferred. This task has one correct label per example. A pair would have to be made up (the gold label against a wrong one). That is a classification loss written in another form, and it adds no information that supervised fine-tuning does not already use.
2. **An honest setup is hard.** A pair based on "closer to the gold severity is better" (ordinal preference) is the only idea that uses more than the gold label. It is still synthetic, and the gain over the plain run could not be separated from the effect of simply training longer.
3. **Cost and risk on a T4.** DPO needs the log-probabilities of a reference model for every pair, so each step costs more than a supervised step. Risks: the model can move away from the answer format (unparseable outputs), it can amplify the label-source shift, and it needs its own tuning (the strength of the preference term) that would have to be done on validation data.
4. **Better uses of the same time:** the Tier 1 checks and the label-source ablation answer questions that matter more for this project.

If a real preference signal appears later (for example analysts who rank explanations), it can be reconsidered then.

## When a result may be reported

| Status | May appear in the README and the results tables? |
|---|---|
| Planned (no result file) | No |
| Done with a result file listed in [results-ledger.md](results-ledger.md) | Yes, exactly as the file says, with its limits |
| Smoke test or `--max_steps` test (`results/smoke/`) | No, never |

Limits that always apply: one training seed per configuration, a small model (0.5B parameters), public data only, a test set made of 2025 CVEs, labels that are partly a judgement and that come from two kinds of scorers (NVD and CNA).
