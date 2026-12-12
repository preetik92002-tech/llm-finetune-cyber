# Stage 08: Ablations

**Status:** Done for all 7 planned runs (one seed each): metrics, training time, steps and mean loss. One optional run outside the plan, `abl_natural_mix`, is also done. An optional seed check (`abl_r16_n1000` with two more training seeds) is also done.

## Goal

This stage changes one thing at a time (LoRA rank, number of training examples, or the share of CNA labels) and measures again, to learn what matters.
Every ablation has its own config, output folder and result file, so it can never overwrite the main run.

## Concepts

- An [ablation](../glossary.md#ablation) changes one setting and keeps the rest fixed, so a difference has one cause.
- **Rank** (8, 16, 32): how large the LoRA adapter is. Alpha is twice the rank in each run.
- **Data size** (1,000, 2,000, 4,000 severity examples): how much training data helps. The 4,000 point is the same run as rank 16 in the rank group.
- **Label source** (16% or 50% CNA labels in a 1,600-example training set): the test file is 62.1% CNA labels and the main training set 16.0%. See [stage 04](../stage-04-dataset-building/README.md).
- The main run (rank 16, 4,000 severity examples, **two epochs**) is not the same as `abl_r16_n4000` (one epoch). Compare ablations with each other, and the main run only with a note about the epochs.
- All ablations use **one epoch** (the main run uses two) and the same seed, batch size, 2,000 ATT&CK examples and evaluation settings. They must never be mixed with the main run in a table.
- One seed per run. A difference smaller than the bootstrap interval is "no clear difference" ([protocol](../evaluation-protocol.md#7-confidence-intervals-and-significance)).
- A table of placeholders is not a result. The runner writes no table or chart until at least one run has a result file ([E10](../errors-and-fixes.md#e10)).

## Flowchart

```mermaid
flowchart TD
    A["configs/ablations/plan.yaml"] --> B["For each run in --only"]
    B --> C{"results/RUN.json exists?"}
    C -- yes --> D["Skip"]
    C -- no --> E["train.py with the run's own config and output folder"]
    E --> F["evaluate.py with the shared settings"]
    F --> G["results/RUN.json and RUN_predictions.jsonl"]
    D --> H["results/ablations.md and ablations.png"]
    G --> H
```

## What the code does

- [configs/ablations/plan.yaml](../../configs/ablations/plan.yaml): the 7 runs with group, rank, severity examples, CNA share and planned steps (calculated from the config, not measured).
- `configs/ablations/abl_*.yaml`: one config per run. They differ from [configs/qlora_05b.yaml](../../configs/qlora_05b.yaml) only in rank and alpha, the number of severity examples (`max_samples_per_class`), the training file (label-source runs), the output folder, `results_subdir: ablations` and one epoch.
- [src/make_label_source_sets.py](../../src/make_label_source_sets.py): builds the two label-source training sets (400 examples per class, nested, seeded) from `severity_train.jsonl`. It writes to `data/processed/ablation/`, which git ignores.
- [src/run_ablations.py](../../src/run_ablations.py): trains and evaluates the runs named with `--only`, skips runs that have a result file, continues after a failed run, and builds `results/ablations.md` and `results/ablations.png`. `--dry-run` prints the plan, `--only-report` rebuilds the report, `--resume` continues a training run from its newest checkpoint.

| Run | Group | Severity examples | Rank | Planned steps |
|---|---|---|---|---|
| `abl_r8_n4000` | rank | about 4,000 | 8 | 375 |
| `abl_r16_n4000` | rank and size | about 4,000 | 16 | 375 |
| `abl_r32_n4000` | rank | about 4,000 | 32 | 375 |
| `abl_r16_n2000` | size | about 2,000 | 16 | 250 |
| `abl_r16_n1000` | size | about 1,000 | 16 | 187 |
| `abl_cna16` | label source | 1,600 (16% CNA) | 16 | 225 |
| `abl_cna50` | label source | 1,600 (50% CNA) | 16 | 225 |

## How to run

On Colab, in `notebooks/colab_experiments.ipynb` (cells 2.1 to 2.4), or in a terminal:

```
python src/make_label_source_sets.py
python src/run_ablations.py --dry-run
python src/run_ablations.py --output-root /content/drive/MyDrive/cyber-slm/ablations --only abl_r16_n4000
python src/run_ablations.py --only-report
```

The time of a run is unknown until measured. Plan one or two runs per 2-hour session.

## Results and metrics

| Run | Planned steps | Optimizer steps (measured) | Severity macro-F1, natural test (all / NVD / CNA) | ATT&CK exact match |
|---|---|---|---|---|
| abl_r8_n4000 | 375 | 372 | 0.381 / 0.397 / 0.352 | 0.066 (parent 0.247) |
| abl_r16_n4000 | 375 | 372 | 0.383 / 0.394 / 0.356 | 0.176 (parent 0.370) |
| abl_r32_n4000 | 375 | 372 | 0.375 / 0.392 / 0.349 | 0.270 (parent 0.448) |
| abl_r16_n2000 | 250 | 248 | 0.381 / 0.425 / 0.334 | 0.116 (parent 0.299) |
| abl_r16_n1000 | 187 | 187 | 0.285 / 0.297 / 0.266 | 0.113 (parent 0.310) |
| abl_cna16 | 225 | 225 | 0.334 / 0.383 / 0.287 | 0.109 (parent 0.282) |
| abl_cna50 | 225 | 225 | 0.303 / 0.360 / 0.262 | 0.113 (parent 0.290) |

**How to read these results.** Each group changes one thing and keeps the rest fixed.
- **Rank** (`abl_r8_n4000`, `abl_r16_n4000`, `abl_r32_n4000`): the size of the adapter. Does a bigger adapter help? Alpha changes with the rank (alpha = 2 x rank), as in the main run.
- **Size** (`abl_r16_n1000`, `abl_r16_n2000`, `abl_r16_n4000`): the number of severity training examples. Does more data help? Fewer examples also means fewer steps.
- **Label source** (`abl_cna16`, `abl_cna50`): the share of CNA labels in training (16% or 50%), with the same 1,600 examples per set and the same class balance. Does more CNA training data change the NVD and CNA scores?

Every run has 1 epoch, seed 42 and the same evaluation files (natural test 1,000 examples, balanced test 600, ATT&CK test 1,642). There is one seed per run, so a small difference between two runs may be noise. No paired test between ablation runs has been run. Compare runs inside a group, and never with the main run (2 epochs) without saying so.

Every row is **1 epoch**. Planned steps are calculated from the config, not measured. Source of each row: `results/<run>.json` (all numbers were checked against `results/ablations.md` and `docs/results-ledger.md`; no mismatch). Steps, time and loss are in `results/ablations/train_abl_<run>.json` (the file of `abl_r16_n4000` is the full training log; the other seven are small summaries without the loss of every step).

`abl_cna16` and `abl_cna50` train on 1,600 severity examples, and `abl_r16_n4000` on 4,000. Compare the two label-source runs with each other, not with the rank runs.

**The reference run `abl_r16_n4000` (1 epoch).** 372 optimizer steps in 856.9 s (14 min 16.9 s), mean training loss 0.7638. Severity macro-F1: natural 0.383 (NVD 0.394, CNA 0.356), balanced 0.466 (NVD 0.503, CNA 0.417). Unparseable: 4 natural, 1 balanced. ATT&CK: exact 0.176, parent 0.370, 88 predicted ids not in the data. The made-up CVE id check was not run for ablations.

**Do not mix with the main run.** The main run (`qlora_05b`) used the same data and rank but **2 epochs**: severity macro-F1 0.400 natural and 0.485 balanced, ATT&CK exact 0.421. The two differ in the number of epochs, so a difference between them is about training length, not about an ablation setting. Ablations are compared only with each other. A labelled side-by-side:

| Run | Epochs | Severity macro-F1, natural / balanced | ATT&CK exact | Training time |
|---|---|---|---|---|
| `abl_r16_n4000` (ablation reference) | 1 | 0.383 / 0.466 | 0.176 | 857 s |
| `qlora_05b` (main run, not an ablation) | 2 | 0.400 / 0.485 | 0.421 | 1746 s |

One seed each, no paired test between them.

![Three charts of natural-test macro-F1 for the ablation runs: by number of severity examples, by LoRA rank and by CNA share in training](../images/ablations.png)

Natural-test macro-F1, one seed per point: 0.285, 0.381 and 0.383 for 1,000, 2,000 and 4,000 severity examples; 0.381, 0.383 and 0.375 for rank 8, 16 and 32; with 16% and 50% CNA labels in training the NVD scores are 0.383 and 0.360 and the CNA scores 0.287 and 0.262. The seed check below shows a spread of 0.089 on one config, so small differences may be noise.

**Training of each run** (source: `results/ablations/train_abl_<run>.json`, Colab Tesla T4, fp16, 1 epoch).

| Run | Planned steps | Measured steps | Training time | Mean training loss |
|---|---|---|---|---|
| abl_r8_n4000 | 375 | 372 | 872 s (871.6) | 0.8251 |
| abl_r16_n4000 | 375 | 372 | 857 s (856.9) | 0.7638 |
| abl_r32_n4000 | 375 | 372 | 881 s (881.3) | 0.7153 |
| abl_r16_n2000 | 250 | 248 | 593 s (593.4) | 0.9468 |
| abl_r16_n1000 | 187 | 187 | 426 s (426.3) | 1.0601 |
| abl_cna16 | 225 | 225 | 545 s (544.8) | 1.0117 |
| abl_cna50 | 225 | 225 | 530 s (530.4) | 0.9728 |
| `abl_natural_mix` (optional) | 375 | 371 | 862 s (861.9) | 0.7532 |

The mean loss is taken over different training data in each run. Do not read it as a quality score, and do not compare it between runs with different data. The measured steps are below the planned steps for `abl_r8_n4000`, `abl_r16_n4000`, `abl_r32_n4000` (372 of 375), `abl_r16_n2000` (248 of 250) and `abl_natural_mix` (371 of 375). For the main run, cell 1.11 confirmed that TRL dropped 50 of 6,000 examples as fully masked, and the cause is not confirmed (see [metrics](../metrics.md)). For the ablation runs the number of dropped examples was not measured, so the gap between planned and measured steps is not explained. Possible reason, not tested: the same dropping step.

**What the table shows, and what it does not.** Each run has one seed. A difference of a few thousandths may be noise, and no paired test or bootstrap interval was run between ablation runs. Every reason below is a possible reason, not tested.

| Group | What the numbers show | Possible reason, not tested |
|---|---|---|
| Rank (8, 16, 32) | Natural macro-F1 is 0.381, 0.383 and 0.375: no visible difference. ATT&CK exact match is 0.066, 0.176 and 0.270, so it rises with rank in this table. | The ATT&CK gap may be a real rank effect or one-seed noise. Only more seeds would tell. |
| Size (1,000, 2,000, 4,000) | Natural macro-F1 is 0.285, 0.381 and 0.383. The 1,000 run is lower; the 2,000 and 4,000 runs are 0.002 apart. | The 1,000 run also had fewer steps (187 planned). Steps and data size changed together. |
| Label source (16% or 50% CNA, 1,600 examples) | Natural macro-F1 is 0.334 (16%) and 0.303 (50%). CNA-only macro-F1 is 0.287 and 0.262. | More CNA labels in training did not raise the CNA score here. The reason is unknown. |

`results/ablations.md` has the full table and `results/ablations.png` the charts.

### Remaining

Nothing is pending for the 7 planned runs or the seed check. Pending: the post-hoc correction ([stage 10](../stage-10-extensions/README.md)).

**Optional, outside the plan: the natural class mix (`abl_natural_mix`).** On the natural test file the main model answered MEDIUM 253 times for 510 true MEDIUM examples. This run tests one possible reason: training was class-balanced while the test file is 51% MEDIUM. `src/make_natural_mix_set.py` builds 4,000 severity examples with the test file's class mix (CRITICAL 518, HIGH 1,376, MEDIUM 2,000, LOW 106). MEDIUM is 50.0%, not 51.0%, because the training file holds only 2,000 MEDIUM examples. Only the label counts of the test file are read, no test text. The config is `configs/optional/abl_natural_mix.yaml`. It is not in `configs/ablations/plan.yaml`.

Settings: 1 epoch, rank 16, seed 42, 4,000 severity and 2,000 ATT&CK examples, Colab Tesla T4. 371 steps in 862 s, mean training loss 0.7532. Source: `results/abl_natural_mix.json` and `results/ablations/train_abl_natural_mix.json`.

| | Natural test (n = 1,000) | Balanced test (n = 600) |
|---|---|---|
| Macro-F1 (all / NVD / CNA) | 0.421 / 0.465 / 0.355 | 0.362 / 0.429 / 0.287 |
| Accuracy | 0.619 | 0.430 |
| MEDIUM true / predicted | 510 / 615 | 150 / 336 |
| MEDIUM precision / recall | 0.675 / 0.814 | 0.396 / 0.887 |
| LOW recall | 0.000 (0 of 26) | 0.000 (0 of 150) |

The best matching reference is `abl_r16_n4000`: same rank, epochs, seed, 4,000 severity and 2,000 ATT&CK examples. It differs only in the class mix of the training file. It has natural 0.383, balanced 0.466, MEDIUM predicted 247 of 510 (recall 0.359). The main run (`qlora_05b`) is not a match: it trained for 2 epochs.

Possible reason, not tested: the natural mix moves answers toward MEDIUM (615 answers for 510 true MEDIUM), which lifts the natural score and lowers the balanced score, and LOW (106 training examples, 2.6%) is never answered correctly. This is one seed. **Two runs exist.** A second run of `abl_natural_mix` with the same seed (Colab folder `tier2_2`, 12 Dec) was not imported. The files in `results/` are from the first run (11 Dec). The first run trained for 861.9 s (log and `results/ablations/train_abl_natural_mix.json`, shown as 862 s here). The second trained for 847.2 s (its own log and json). Both had 371 steps and mean loss 0.7532. Second run, natural test: macro-F1 0.422, accuracy 0.620 (first run 0.421 and 0.619); balanced: macro-F1 0.366 (first run 0.362). 1 answer changed on the natural file and 2 on the balanced file, from the confusion matrices. Possible reason, not tested: nondeterminism on the GPU, so even the same seed gives slightly different numbers. ECE is not available: label probabilities were not saved for this run (`save_label_probs` was False), and calibration was computed for the main run only. ATT&CK exact 0.155, parent 0.322.

**Optional, outside the plan: seed variance of `abl_r16_n1000` (training seeds 42, 43 and 44).** Not part of the main ablation table above. Config: `configs/optional/abl_r16_n1000_seed43.yaml` and `..._seed44.yaml`, Colab cell 2.4c. Done on Colab, Tesla T4, 187 steps each.

| Training seed | Natural macro-F1 (all / NVD / CNA) | Balanced macro-F1 (all) | ATT&CK exact | MEDIUM answers on natural (true: 510) | Training time | Mean training loss |
|---|---|---|---|---|---|---|
| 42 (plan run `abl_r16_n1000`) | 0.285 / 0.297 / 0.266 | 0.362 | 0.113 | 213 | 426 s | 1.0601 |
| 43 | 0.245 / 0.282 / 0.215 | 0.362 | 0.133 | 113 | 426 s | 1.0636 |
| 44 | 0.334 / 0.380 / 0.293 | 0.379 | 0.108 | 392 | 433 s | 1.0819 |
| Spread (largest minus smallest) | 0.089 / 0.098 / 0.077 | 0.017 | 0.025 | 279 | | |

Sources: `results/abl_r16_n1000.json`, `results/abl_r16_n1000_seed43.json`, `results/abl_r16_n1000_seed44.json` and the matching `results/ablations/train_abl_r16_n1000*.json`. Every run is rank 16, 250 severity examples per class (about 1,000), 2,000 ATT&CK examples, 1 epoch. In each result file `run.seed` is 42: that is the **evaluation** seed. The **training** seed is `config.seed` in the training file (42, 43 and 44).

**What it shows.** On this one config the natural macro-F1 moves by 0.089 between seeds (0.245 to 0.334). The rank differences of the main table (0.375 to 0.383, a gap of 0.008) are inside that spread, so they cannot be told apart from noise. The same holds for the gap between the 2,000- and 4,000-example runs (0.381 and 0.383). The balanced macro-F1 moves much less (0.017), and the ATT&CK exact match by 0.025. The number of MEDIUM answers on the natural file moves from 113 to 392, so the "253 MEDIUM answers" of the main run is also seed-sensitive.

**What it does not show.** One config (1,000 severity examples), three seeds. The spread of a 4,000-example run may be smaller or larger, so I do not apply 0.089 to the other runs, and I do not call any rank or size effect real or noise. The ATT&CK rank gap (0.066, 0.176, 0.270) is larger than the 0.025 spread seen here, but it comes from other runs, so no claim is made. The seed changes the LoRA start values, the order of the examples and which 250 examples per class are picked, so these three effects are mixed. Three values are not an interval.

## Why this works

**The idea.** An [ablation](../glossary.md#ablation) changes one setting and keeps everything else fixed, so a difference in the result has one possible cause. It turns "this run got 0.400" into "this setting matters this much".

**A worked example from this repo.** The plan changes three things, one at a time: the LoRA rank (8, 16, 32), the number of severity examples (1,000, 2,000, 4,000) and the CNA share in training (16% or 50%). All runs use one epoch. The planned optimizer steps follow from the data size: (severity + 2,000 ATT&CK examples) / 16 per step, so 6,000 / 16 = 375 steps, 4,000 / 16 = 250, 3,000 / 16 = 187 and 3,600 / 16 = 225 (the label-source sets have 1,600 severity examples). These numbers are calculated, not measured.

**Common mistakes.**
- Comparing an ablation (one epoch) with the main run (two epochs) as if only the rank differed.
- Changing two settings at once, so the cause of a difference is unknown.
- Reading a difference smaller than the bootstrap interval as real. With one seed per run, small differences can be noise.
- Letting an ablation overwrite the main run. Here each run has its own config, folder and result file.

## Errors faced in this stage

- [E10](../errors-and-fixes.md#e10): the earlier script wrote a results table although every run had failed.

## What was learned

- Never publish a table that has no measured numbers.
- Change one thing at a time. Otherwise the cause of a difference is unknown.
- Give every experiment its own config, folder and result file, so the main run cannot be overwritten by accident.

## Navigation

Previous: [Stage 07: Evaluation](../stage-07-evaluation/README.md) | [Home](../../README.md) | Next: [Stage 09: Results and model card](../stage-09-results-and-model-card/README.md)
