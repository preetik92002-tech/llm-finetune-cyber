# Stage 08: Ablations

**Status:** In progress. 1 of the 7 planned runs is done: `abl_r16_n4000`, the reference run of the rank and size groups.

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
| abl_r8_n4000 | 375 | Pending | Pending | Pending |
| abl_r16_n4000 | 375 | 372 | 0.383 / 0.394 / 0.356 | 0.176 (parent 0.370) |
| abl_r32_n4000 | 375 | Pending | Pending | Pending |
| abl_r16_n2000 | 250 | Pending | Pending | Pending |
| abl_r16_n1000 | 187 | Pending | Pending | Pending |
| abl_cna16 | 225 | Pending | Pending | Pending |
| abl_cna50 | 225 | Pending | Pending | Pending |

**How to read these results.** Each group changes one thing and keeps the rest fixed.
- **Rank** (`abl_r8_n4000`, `abl_r16_n4000`, `abl_r32_n4000`): the size of the adapter. Does a bigger adapter help? Alpha changes with the rank (alpha = 2 x rank), as in the main run.
- **Size** (`abl_r16_n1000`, `abl_r16_n2000`, `abl_r16_n4000`): the number of severity training examples. Does more data help? Fewer examples also means fewer steps.
- **Label source** (`abl_cna16`, `abl_cna50`): the share of CNA labels in training (16% or 50%), with the same 1,600 examples per set and the same class balance. Does more CNA training data change the NVD and CNA scores?

Every run has 1 epoch, seed 42 and the same evaluation files (natural test 1,000 examples, balanced test 600, ATT&CK test 1,642). There is one seed per run, so a small difference between two runs may be noise. No paired test between ablation runs has been run. Compare runs inside a group, and never with the main run (2 epochs) without saying so.

Every row is **1 epoch**. Planned steps are calculated from the config, not measured. Source of the done row: `results/abl_r16_n4000.json` and `results/ablations/train_abl_r16_n4000.json`.

**The reference run `abl_r16_n4000` (1 epoch).** 372 optimizer steps in 856.9 s (14 min 16.9 s), mean training loss 0.7638. Severity macro-F1: natural 0.383 (NVD 0.394, CNA 0.356), balanced 0.466 (NVD 0.503, CNA 0.417). Unparseable: 4 natural, 1 balanced. ATT&CK: exact 0.176, parent 0.370, 88 predicted ids not in the data. The made-up CVE id check was not run for ablations.

**Do not mix with the main run.** The main run (`qlora_05b`) used the same data and rank but **2 epochs**: severity macro-F1 0.400 natural and 0.485 balanced, ATT&CK exact 0.421. The two differ in the number of epochs, so a difference between them is about training length, not about an ablation setting. Ablations are compared only with each other. A labelled side-by-side:

| Run | Epochs | Severity macro-F1, natural / balanced | ATT&CK exact | Training time |
|---|---|---|---|---|
| `abl_r16_n4000` (ablation reference) | 1 | 0.383 / 0.466 | 0.176 | 857 s |
| `qlora_05b` (main run, not an ablation) | 2 | 0.400 / 0.485 | 0.421 | 1746 s |

One seed each, no paired test between them.

When more runs finish, `results/ablations.md` has the full table and `results/ablations.png` the charts.

### Next runs (prepared, not run)

The remaining six runs have one cell each in `notebooks/colab_experiments.ipynb` (cells 2.3.1 to 2.3.6), in this order. Each cell runs:

```
python -u src/run_ablations.py --output-root "$ABLATION_ROOT" --only <run name>
```

Only one time was measured: `abl_r16_n4000` trained in 856.9 s (14 min 16.9 s, about 2.30 s per step), and its whole cell took about 22 min. The estimates scale the training part by the planned steps and add the rest of the cell (about 7.7 min). They are estimates, and the other runs may differ.

| Order | Run | Planned steps | Expected whole cell |
|---|---|---|---|
| 1 | `abl_r8_n4000` | 375 | about 22 min |
| 2 | `abl_r32_n4000` | 375 | about 22 min |
| 3 | `abl_cna16` | 225 | about 16 min |
| 4 | `abl_cna50` | 225 | about 16 min |
| 5 | `abl_r16_n2000` | 250 | about 17 min |
| 6 | `abl_r16_n1000` | 187 | about 15 min |

The CNA runs need cell 2.1 in the same Colab session, because their training files are not in git.

**Optional, not part of the plan: the natural class mix.** On the natural test file the model answered MEDIUM 253 times for 510 true MEDIUM examples. One possible reason, not tested, is that training was class-balanced while the test file is 51% MEDIUM. A run to test this is prepared but not planned: `src/make_natural_mix_set.py` builds 4,000 severity examples with the test file's class mix (CRITICAL 518, HIGH 1,376, MEDIUM 2,000, LOW 106). MEDIUM is 50.0%, not 51.0%, because the training file holds only 2,000 MEDIUM examples. Only the label counts of the test file are read, no test text. The config `configs/optional/abl_natural_mix.yaml` is the reference run with this one file changed, and notebook cell 2.4b runs it. It is not in `configs/ablations/plan.yaml` and runs only if the author decides to.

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
