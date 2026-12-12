# Stage 09: Results and model card

**Status:** In progress. The model card holds the numbers of the main run and of the Tier 1 checks. The ablations, the error-analysis sorting, the license and the Hub repository name are still Pending. Nothing has been uploaded.

## Goal

This stage gathers the final measured numbers in one place and publishes the adapter with an honest [model card](../glossary.md#model-card).
Only numbers that were measured go in.

## Concepts

- A model card tells a reader what the model was trained on, how it was tested, what it is good and bad at, and how it should be used.
- Intended use here is defensive and educational work with public data only. It is not a replacement for the official CVSS score or analyst judgement, and not for building attacks.
- The card must state the limitations that were found: uneven classes, a mix of NVD and CNA labels, and a model that was trained to always answer with a label (see the [hallucination](../glossary.md#hallucination) check in stage 07).

## Flowchart

```mermaid
flowchart LR
    A["Evaluation and ablation results"] --> B["Fill MODEL_CARD.md (no TODO left)"]
    B --> C["upload_to_hub.py checks"]
    C --> D["Adapter + card on the Hub (private by default)"]
```

## What the code does

- [MODEL_CARD.md](../../MODEL_CARD.md): the draft card. It lists data sources, processing, planned training settings, an evaluation table, limitations and intended use. Every unmeasured value is marked `TODO`.
- [src/collect_results.py](../../src/collect_results.py) and [docs/results-ledger.md](../results-ledger.md): a table of every reported number, its source file and its status (Done or Planned). It is generated, and a number with status Planned is not a result.
- [src/upload_to_hub.py](../../src/upload_to_hub.py): needs `HF_TOKEN`, checks that the adapter folder has `adapter_config.json` and weights, and refuses to upload while the card still contains `TODO` (override with `--allow-todo`). It uploads the adapter without checkpoints or optimizer files, and the card as the repo's `README.md`. The repo is private unless `--public` is passed.

## How to run

After training and evaluation:

```
python src/upload_to_hub.py --adapter outputs/qlora_main --repo-id <your-hub-user>/<repo-name>
```

## Results and metrics

| Item | Value |
|---|---|
| Severity macro-F1, natural / balanced test (one run, one seed) | 0.400 / 0.485 (TF-IDF baseline: 0.448 / 0.549) |
| ATT&CK exact match / parent technique | 0.421 / 0.572 |
| Paired test against TF-IDF (macro-F1 difference, natural all) | -0.047 [95% interval -0.076 to -0.018] |
| Calibration (ECE, natural / balanced) | 0.141 / 0.119 (overconfident) |
| ARC-Easy forgetting check (base / fine-tuned) | 0.640 / 0.637, McNemar p = 1.0 |
| Ablations | Done for 7 of 7 runs (1 epoch, one seed) |
| Model card complete (no TODO left) | Pending (the license, the Hub repository name and the checks above) |
| Adapter published | Pending |

![Confusion matrix of the fine-tuned model on the natural severity test file](../images/finetuned_05b_severity_test_confusion.png)

Natural test file (n = 1,000): accuracy 0.448 and macro-F1 0.400. The model answered MEDIUM 253 times for 510 true MEDIUM examples.

![Reliability chart of the fine-tuned model on the natural severity test file](../images/finetuned_05b_severity_test_reliability.png)

Natural test file: expected calibration error 0.141. Mean confidence is 0.590 and accuracy 0.449, so the model is overconfident.

![Three charts of natural-test macro-F1 for the ablation runs: by number of severity examples, by LoRA rank and by CNA share in training](../images/ablations.png)

Natural-test macro-F1, one seed per point: 0.285, 0.381 and 0.383 for 1,000, 2,000 and 4,000 severity examples; 0.381, 0.383 and 0.375 for rank 8, 16 and 32; with 16% and 50% CNA labels in training the NVD scores are 0.383 and 0.360 and the CNA scores 0.287 and 0.262. The seed check below shows a spread of 0.089 on one config, so small differences may be noise.

## What the results mean

Read from `results/*.json` and the predictions files. One training run, one seed. Paired tests against TF-IDF are done.

| Question | What the files show |
|---|---|
| Did fine-tuning help? | Yes, against the base model: severity macro-F1 0.057 (zero-shot) and 0.250 (few-shot) to 0.400 on the natural file; ATT&CK exact match 0.000 to 0.421. |
| Is it the best severity model here? | No. TF-IDF is higher on macro-F1 in all six groups. The 95% interval of the difference is below 0 for all labels and NVD labels on both files (natural all: -0.047, from -0.076 to -0.018), and includes 0 for CNA labels. |
| Is its confidence trustworthy? | No. It is overconfident: mean confidence 0.590 against accuracy 0.449 on the natural file (ECE 0.141), 0.603 against 0.484 on the balanced file (ECE 0.119). |
| Did it forget general knowledge? | No clear change: 300 ARC-Easy questions, 0.640 (base) and 0.637 (fine-tuned), McNemar p = 1.0. |
| Does merging the adapter change the answers? | Slightly: 196 of 200 identical; accuracy 0.455 (adapter) and 0.435 (merged). |
| What kind of severity mistakes? | Mostly one level off: 458 of 549 wrong labelled answers on the natural file, 228 of 309 on the balanced file. LOW is over-predicted on the natural file (181 answers, 26 true) and MEDIUM under-predicted (253 answers, 510 true). Possible reason (balanced training set against 51% MEDIUM in the natural test): not tested. |
| Does the label source matter? | The three models and TF-IDF all score higher on NVD than on CNA labels. The gap is smaller for the fine-tuned model (0.051) than for TF-IDF (0.096). |
| Does it know what it does not know? | No. All three models gave a severity for 50 of 50 made-up CVE ids. |
| ATT&CK for unseen groups? | 0.421 exact, 0.572 parent technique, on groups and software that were not in training. 45 answers use ids that are not in the project's data. |

## Why this works

**The idea.** A model card is the honest summary of a model: what it was trained on, how it was tested, where it is weak and how it should not be used. The [results ledger](../results-ledger.md) makes every number in it traceable to a file, so no number can drift from its source.

**A worked example from this repo.** The ledger lists 81 numbers, 62 of them Done (each with its source file) and 19 Planned. The mean training loss 0.5353 comes from `results/train_qlora_05b_summary.json`, not from `results/train_qlora_05b.json`, because the second file was overwritten ([E23](../errors-and-fixes.md#e23)). The card reports the result against TF-IDF as it is.

**Common mistakes.**
- Reporting only the comparison that looks good (here: against the base model) and leaving out the stronger baseline.
- Copying numbers by hand into the card, so they drift from the result files.
- Publishing before the license is decided and the `TODO` cells are filled.

## Errors faced in this stage

None yet. E10 ([errors-and-fixes.md](../errors-and-fixes.md#e10)) is the reason this stage shows "Pending" instead of a placeholder table.

## What was learned

- A model card is part of the result, not an extra.
- An upload script that refuses unfinished work is cheaper than correcting a published card.

## Navigation

Previous: [Stage 08: Ablations](../stage-08-ablations/README.md) | [Home](../../README.md) | Next: [Stage 10: Extensions](../stage-10-extensions/README.md)
