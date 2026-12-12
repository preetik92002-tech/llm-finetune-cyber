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

### Tier 1 checks (done, except the manual error sorting)

The checks ran on Colab after the main evaluation (`notebooks/colab_experiments.ipynb`). The fine-tuned model was evaluated again on both severity files to save the CVE id and the label probabilities of every answer (`results/finetuned_05b_probs.json`). That re-run gives exactly the same scores as the main evaluation.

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

![Reliability chart of the fine-tuned model on the natural severity test file](../images/finetuned_05b_severity_test_reliability.png)

Natural test file: expected calibration error 0.141. Mean confidence is 0.590 and accuracy 0.449, so the model is overconfident.

![Reliability chart of the fine-tuned model on the balanced severity test file](../images/finetuned_05b_severity_test_balanced_reliability.png)

Balanced test file: expected calibration error 0.119. Mean confidence is 0.603 and accuracy 0.484.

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

**Observation during the calibration run.** While computing the label probabilities, the log of cell 1.2 shows a CUDA out-of-memory warning: an allocation of 4,844,421,120 bytes (4.8 GB) failed with 1,832,714,240 bytes (1.8 GB) free. The run still finished, and every readable answer (997 natural, 599 balanced) has probabilities ([E26](../errors-and-fixes.md#e26)).

Rules for every number: [evaluation-protocol.md](../evaluation-protocol.md). Plans of the remaining checks: [roadmap-advanced.md](../roadmap-advanced.md).

## Results and metrics

One run per row, seed 42, one training run. Paired intervals and tests against TF-IDF are in the section above. Source files: `results/zeroshot_05b.json`, `fewshot_05b.json`, `finetuned_05b.json`, `baseline_majority.json`, `baseline_tfidf.json`. The full tables, including the NVD and CNA accuracy and per-class F1, are in [metrics.md](../metrics.md#stage-07-evaluation).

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
- It is **below the TF-IDF baseline** on severity in this single run (0.400 against 0.448, and 0.485 against 0.549). The paired test shows the gap is clear on macro-F1 for all labels and for NVD labels on both files, and not clear for CNA labels (see above).
- The zero-shot model answered CRITICAL for 995 of 1,000 natural test examples, so its scores say little. The few-shot model answered MEDIUM 685 times.
- The fine-tuned model answered LOW 181 times on the natural file, for 26 true LOW examples. A possible reason is the class-balanced training set; not tested.
- The ATT&CK baselines show how much the prompt format matters: zero-shot cannot produce a technique id at all (all 1,642 outputs unparseable), and few-shot produces ids that are almost all outside the data (1,617 of 1,642).
- All three models answered with a severity for all 50 made-up CVE ids.

![Model comparison](../images/evaluation_scores.png)

![NVD and CNA labels](../images/evaluation_by_source.png)

![Confusion matrix of the fine-tuned model on the natural severity test file](../images/finetuned_05b_severity_test_confusion.png)

Natural test file (n = 1,000): accuracy 0.448 and macro-F1 0.400. The model answered MEDIUM 253 times for 510 true MEDIUM examples.

![Confusion matrix of the fine-tuned model on the balanced severity test file](../images/finetuned_05b_severity_test_balanced_confusion.png)

Balanced test file (n = 600, 150 per class): accuracy 0.483 and macro-F1 0.485.

![Bar chart of ATT&CK exact match, parent technique match and unparseable outputs for the fine-tuned model](../images/finetuned_05b_attack_accuracy.png)

ATT&CK test file (n = 1,642): exact match 0.421, parent technique 0.572, unparseable 0.000.

## What the results mean

Everything in this section is read from `results/*.json` and `results/*_predictions.jsonl`. A guess is marked "possible reason, not tested". One training run, one seed. Paired tests against TF-IDF are in the Tier 1 section above.

**Severity, natural test file (fine-tuned model).** The confusion matrix (rows are the gold label, columns the answer):

| Gold \ answer | CRITICAL | HIGH | MEDIUM | LOW | unparseable |
|---|---|---|---|---|---|
| CRITICAL (127) | **76** | 42 | 4 | 5 | 0 |
| HIGH (337) | 85 | **159** | 49 | 44 | 0 |
| MEDIUM (510) | 33 | 163 | **196** | 115 | 3 |
| LOW (26) | 0 | 5 | 4 | **17** | 0 |

- 448 answers are right. Of the 549 wrong answers that have a label, 458 are one level away from the gold label (counted from the table). Only 91 are two or more levels away.
- The largest kinds of mistakes are MEDIUM answered as HIGH (163) and MEDIUM answered as LOW (115).
- LOW has high recall and low precision: 17 of the 26 LOW examples are found (recall 0.654), but only 17 of the 181 LOW answers are right (precision 0.094). On the balanced file the model answered LOW 150 times for 150 LOW examples (78 right). Possible reason: the main run trained on 1,000 LOW examples out of 4,000 severity examples (25%), while LOW is 2.6% of the natural test file; not tested.
- The 4 unparseable answers of the fine-tuned model (3 natural, 1 balanced) all describe Linux kernel output instead of giving a label. Possible reason: those descriptions look like log text; not tested.

**Severity, balanced test file (fine-tuned model).** The confusion matrix (from `results/finetuned_05b_probs.json`, the same answers as the main evaluation):

| Gold \ answer | CRITICAL | HIGH | MEDIUM | LOW | unparseable |
|---|---|---|---|---|---|
| CRITICAL (150) | **95** | 44 | 2 | 9 | 0 |
| HIGH (150) | 43 | **56** | 30 | 20 | 1 |
| MEDIUM (150) | 7 | 39 | **61** | 43 | 0 |
| LOW (150) | 8 | 35 | 29 | **78** | 0 |

- F1 per class: CRITICAL 0.627, HIGH 0.346, MEDIUM 0.449, LOW 0.520. HIGH is the weakest class: 56 of 150 right, 43 answered as CRITICAL and 30 as MEDIUM.
- Of the 309 wrong answers that have a label, 228 are one level away from the gold label and 81 are two or more levels away (64 two levels, 17 three levels), counted from `results/finetuned_05b_probs_predictions.jsonl`. On the natural file the same count is 458 one level, 86 two levels and 5 three levels, of 549.
- **Observation:** 43 of the 150 LOW examples are answered as HIGH (35) or CRITICAL (8). Possible reason not tested. These are part of the error-analysis plan ([template](../error-analysis-template.md)).
- **Observation about MEDIUM on the natural file:** MEDIUM is 510 of the 1,000 examples (51%), but the model answered MEDIUM only 253 times. 163 MEDIUM examples were answered as HIGH and 115 as LOW. Possible reason: the main run trained on a class-balanced set (25% per class), while the natural test file is 51% MEDIUM; not tested. A training run with the natural class mix could test it; it is proposed and not part of the plan.
- **Calibration:** the model is overconfident on both files (ECE 0.141 natural, 0.119 balanced; see above).

**The base models.** The zero-shot model answered CRITICAL for 995 of the 1,000 natural test examples, so its scores reflect one fixed answer rather than reading. The few-shot model mostly answered MEDIUM (685 of 1,000) and LOW (233).

**ATT&CK (fine-tuned).** 692 of 1,642 answers are exactly right (0.421). Of the 950 wrong answers, 248 name the right parent technique (so parent accuracy is 940 of 1,642, 0.572). The model used 164 different technique ids, while the test file holds 293. 45 answers (15 different ids, most often `T1574.002`, 14 times) are not in the project's data. Whether these are invented ids or real techniques that the data does not contain was not checked.

**The few-shot ATT&CK answers.** The few-shot model answered `T1249.001` 1,266 times. That id is not in the project's data. So few-shot examples taught the model the answer format (only 17 unparseable) but not the content.

**NVD and CNA labels.** The three models and TF-IDF all score higher on NVD-labelled than on CNA-labelled examples, on both test files ("always MEDIUM" is about equal on both). The gap in macro-F1 is 0.051 for the fine-tuned model and 0.096 for TF-IDF on the natural file. From one run and one seed this shows a difference in size, not a cause.

## Why this works

### Generation settings and answer parsing

**The idea.** A generative model writes text, so the evaluation must turn text into a label. Greedy decoding (always the most likely next token) makes the answer repeatable. A fixed rule then reads the label: the first whole word CRITICAL, HIGH, MEDIUM or LOW, or the first `T####` or `T####.###` id. An answer with no match is "unparseable" and counts as wrong.

**A worked example from this repo.** All runs use greedy decoding, 32 new tokens, batch size 8 and seed 42. The zero-shot model could not produce a technique id for any of the 1,642 ATT&CK questions (it wrote things like `Data Exfiltration (ID: 102) - ...`), so all were unparseable. The fine-tuned model answers in the trained format (`T1124 System Time Discovery`) and had 0 unparseable ATT&CK answers.

### Macro-F1 against accuracy

**The idea.** Accuracy counts right answers. Macro-F1 computes F1 (a mix of precision and recall) for each class and takes the plain mean, so every class counts the same.

**A worked example from this repo.** "Always MEDIUM" on the natural test file: accuracy 0.510, because 510 of 1,000 examples are MEDIUM. F1 for MEDIUM is 2 x 0.510 x 1.0 / (0.510 + 1.0) = 0.676, and F1 for the other three classes is 0. Macro-F1 = 0.676 / 4 = 0.169.

### Baselines

**The idea.** A baseline is the score of a simple method on the same test file. A model is only useful if it beats it. Two are used here: "always MEDIUM" (it ignores the text) and TF-IDF word features with logistic regression (it reads the words but knows nothing about language).

**A worked example from this repo.** TF-IDF has macro-F1 0.448 on the natural file and 0.549 on the balanced file. The fine-tuned model has 0.400 and 0.485. Without the TF-IDF row, the fine-tuned model's jump from 0.057 (zero-shot) would look like a full success.

### Calibration

**The idea.** A model is calibrated if its confidence matches how often it is right. The confidence here is the probability of the first token of each label at the answer position, rescaled so the four add up to 1. Expected calibration error (ECE) sorts answers into 10 bins by confidence and averages the gap between confidence and accuracy, weighted by bin size.

**Illustration (made-up numbers, not a result).** If 200 answers have confidence near 0.9 but only 150 of them are right (0.75), that bin adds 0.15 x its share of answers to the ECE. Real numbers need `evaluate.py --save-label-probs` and have not been measured.

### Paired significance tests

**The idea.** Two models answered the same 1,000 examples. Most of the noise is shared: an example that is hard for one is often hard for the other. A paired test uses this. The paired bootstrap resamples the same examples for both models 1,000 times and reports a 95% interval for the difference. McNemar's exact test looks only at the examples where exactly one model is right.

**Illustration (made-up numbers, not a result).** If model A is right and B wrong on 60 examples, and the other way round on 40, McNemar asks whether 60 against 40 is more uneven than a fair coin would give for 100 disagreements. For the real comparison against TF-IDF the answers need CVE ids, which the main evaluation did not save ([E25](../errors-and-fixes.md#e25)).

**Common mistakes.**
- Comparing runs with different decoding settings, batch sizes or test files ([evaluation protocol](../evaluation-protocol.md)).
- Leaving out unparseable answers, which makes a model look better.
- Reporting accuracy alone on uneven classes.
- Calling a difference real without an interval or a test.

## Errors faced in this stage

- [E09](../errors-and-fixes.md#e09): the evaluation script also needs the Colab packages.
- [E25](../errors-and-fixes.md#e25): the predictions of the main evaluation have no CVE ids.
- [E24](../errors-and-fixes.md#e24): TF-IDF is stronger than the fine-tuned 0.5B model on severity (a finding, not a failure).
- [E29](../errors-and-fixes.md#e29): a placeholder adapter config hid a missing adapter in one Colab session. The notebooks now check for both adapter files.

## What was learned

- Pick the metric before looking at results, and choose one that fits uneven classes.
- Count what cannot be parsed. Hiding it would flatter the model.
- A baseline is the only way to know if fine-tuning helped. Here the simple baseline was stronger on severity than the fine-tuned model, which is a useful result.
- Save the id of every example with its answer from the first run. Paired tests need it.

## Navigation

Previous: [Stage 06: QLoRA training](../stage-06-qlora-training/README.md) | [Home](../../README.md) | Next: [Stage 08: Ablations](../stage-08-ablations/README.md)
