# cyber-slm: fine-tuning a small language model on public cybersecurity data

**Summary.** This project fine-tunes a small language model (`Qwen/Qwen2.5-0.5B-Instruct`, 4-bit QLoRA, free Colab T4) on two tasks built from public data: predicting the CVSS v3 severity of a CVE from its description, and naming the MITRE ATT&CK technique that a behaviour description matches. The data pipeline, the baselines and the evaluation tools are built and tested. The main training run and all model results are **Pending**. Every number in this repository comes from a file in `data/processed/` or `results/`, and anything that has not run says Pending.

## Contents

[Problem](#problem-statement) | [Pipeline](#pipeline) | [Status](#status) | [Results](#results) | [Limitations](#limitations) | [Reproduce](#reproduction) | [Structure](#repository-structure) | [License and attributions](#license-and-data-attributions)

Docs: [index](docs/README.md) | [journal](docs/journal.md) | [errors and fixes](docs/errors-and-fixes.md) | [metrics](docs/metrics.md) | [evaluation protocol](docs/evaluation-protocol.md) | [experiment log](docs/experiment-log.md) | [advanced roadmap](docs/roadmap-advanced.md) | [run sheet](docs/run-sheet.md) | [traceable facts](docs/resume-facts.md) | [glossary](docs/glossary.md) | [model card](MODEL_CARD.md)

## Problem statement

Security teams read many short vulnerability texts. Two routine questions are "how severe is this CVE?" and "which ATT&CK technique does this behaviour describe?". A small model that runs on modest hardware could help to triage public text. The questions this project asks:

1. Can a 0.5B model, fine-tuned with a few thousand examples, beat a simple TF-IDF classifier on CVE severity?
2. How well does it name ATT&CK techniques, including techniques of groups it has never seen?
3. How much do the answers depend on who scored the CVE (NVD or a CNA)?

The task is a classification written as text generation. The model is **not** meant to make real security decisions (see the [model card](MODEL_CARD.md)).

## Pipeline

```mermaid
flowchart TD
    A["NVD API (CVEs 2022 to 2025)"] --> C["collect.py"]
    B["MITRE ATT&CK STIX"] --> C
    C --> D["data/raw"]
    D --> E["clean_cves.py"]
    E --> F["cves_clean.jsonl and stats_clean.json"]
    F --> G["build_cve_dataset.py"]
    D --> H["build_attack_dataset.py"]
    G --> I["severity train, val, test, test_balanced"]
    H --> J["attack train, val, test"]
    I --> K["baseline_majority.py and baseline_tfidf.py"]
    I --> L["train.py: smoke test, then QLoRA main run (Colab T4)"]
    J --> L
    L --> M["evaluate.py: zero-shot, few-shot, fine-tuned"]
    K --> N["significance.py: confidence intervals and paired test"]
    M --> N
    M --> O["Tier 1 checks: errors, merge, 4-bit vs fp16, forgetting, calibration"]
    L --> P["Tier 2 ablations: rank, data size, label source"]
    M --> Q["collect_results.py: facts with source files"]
    N --> Q
    O --> Q
    P --> Q
    Q --> R["Model card and optional Hub upload"]
```

## Status

| Stage | Status | Key metric | Page |
|---|---|---|---|
| 01 Setup | Done | Two requirements files (laptop and Colab) | [stage 01](docs/stage-01-setup/README.md) |
| 02 Data collection | Done | 148,056 CVEs read from the raw files; 21,822 ATT&CK relationships | [stage 02](docs/stage-02-data-collection/README.md) |
| 03 Data cleaning | Done | 138,872 clean CVE records | [stage 03](docs/stage-03-data-cleaning/README.md) |
| 04 Dataset building | Done | CVE 7,343 / 1,000 / 1,000 (+600 balanced test). ATT&CK 13,139 / 1,642 / 1,642 | [stage 04](docs/stage-04-dataset-building/README.md) |
| 05 Smoke test | Done (a code check, not a result) | Ran 20 steps on a Tesla T4 | [stage 05](docs/stage-05-smoke-test/README.md) |
| 06 QLoRA training | Pending | Pending | [stage 06](docs/stage-06-qlora-training/README.md) |
| 07 Evaluation | Pending (baselines done) | Pending | [stage 07](docs/stage-07-evaluation/README.md) |
| 08 Ablations | Pending (7 runs planned) | Pending | [stage 08](docs/stage-08-ablations/README.md) |
| 09 Results and model card | Pending (draft card) | Pending | [stage 09](docs/stage-09-results-and-model-card/README.md) |
| 10 Extensions | Planned (roadmap written, nothing run) | Pending | [stage 10](docs/stage-10-extensions/README.md) |

## Results

Test sets: the natural file (1,000 CVEs published in 2025, real class mix) and the balanced file (600, 150 per class). Macro-F1 is shown for all labels and split by who scored the CVE (NVD or CNA). Method, parsing rules and the fairness rule: [evaluation protocol](docs/evaluation-protocol.md). All numbers have a source file in [docs/resume-facts.md](docs/resume-facts.md).

### CVE severity, natural test file (n = 1,000; NVD n = 379, CNA n = 621)

| Model | Accuracy | Macro-F1, all | Macro-F1, NVD labels | Macro-F1, CNA labels |
|---|---|---|---|---|
| Always MEDIUM (baseline) | 0.510 | 0.169 | 0.170 | 0.168 |
| TF-IDF + logistic regression (baseline) | 0.535 | 0.448 | 0.493 | 0.397 |
| Zero-shot base model | Pending | Pending | Pending | Pending |
| Few-shot base model (4 examples) | Pending | Pending | Pending | Pending |
| Fine-tuned model | Pending | Pending | Pending | Pending |

### CVE severity, balanced test file (n = 600; NVD n = 218, CNA n = 382)

| Model | Accuracy | Macro-F1, all | Macro-F1, NVD labels | Macro-F1, CNA labels |
|---|---|---|---|---|
| Always MEDIUM (baseline) | 0.250 | 0.100 | 0.098 | 0.101 |
| TF-IDF + logistic regression (baseline) | 0.552 | 0.549 | 0.638 | 0.490 |
| Zero-shot base model | Pending | Pending | Pending | Pending |
| Few-shot base model (4 examples) | Pending | Pending | Pending | Pending |
| Fine-tuned model | Pending | Pending | Pending | Pending |

Baseline sources: `results/baseline_majority.json`, `results/baseline_tfidf.json`. A baseline difference between the NVD and CNA columns is already visible, which is why the label source is part of every evaluation.

### ATT&CK technique naming (test file n = 1,642)

| Model | Exact match | Parent technique match | Unparseable outputs |
|---|---|---|---|
| Zero-shot base model | Pending | Pending | Pending |
| Few-shot base model | Pending | Pending | Pending |
| Fine-tuned model | Pending | Pending | Pending |

### Checks and experiments

All Pending. Nothing below has run. Plans: [advanced roadmap](docs/roadmap-advanced.md).

| Experiment | Status | Result |
|---|---|---|
| Confidence intervals and paired test against TF-IDF | Planned | Pending |
| Per-class F1 and error analysis (30 sampled mistakes) | Planned | Pending |
| Merge the adapter, adapter size, trainable parameters | Planned | Pending |
| 4-bit against fp16 inference (accuracy, memory, speed) | Planned | Pending |
| Forgetting check on ARC-Easy (300 questions) | Planned | Pending |
| Calibration (expected calibration error) | Planned | Pending |
| LoRA rank 8, 16, 32 | Planned | Pending |
| Training data size 1,000, 2,000, 4,000 severity examples | Planned | Pending |
| Label source: 16% against 50% CNA in training | Planned | Pending |
| Preference tuning (DPO) | Not planned (skip, see roadmap) | none |

### Data, from `data/processed/stats_*.json`

| Item | Value |
|---|---|
| CVEs read from the raw NVD files (2022 to 2025) | 148,056 |
| Clean CVE records (not rejected, v3 severity, not NONE, description long enough) | 138,872 |
| After exact and near-duplicate removal | 122,752 |
| Severity files: train / validation / natural test / balanced test | 7,343 / 1,000 / 1,000 / 600 |
| ATT&CK usable examples; train / validation / test | 16,423; 13,139 / 1,642 / 1,642 |
| CNA share of labels: final train / natural test | 16.0% / 62.1% |

![CVE data funnel](docs/images/cve_funnel.png)

![Label source per split](docs/images/label_source_per_split.png)

## Limitations

- **The label source shifts between train and test.** CNA scores are 16.0% of the final train set and 62.1% of the natural test set. A lower score on the test set could come from this shift and not from the model. The reason for the shift has not been studied. Every severity metric is therefore reported for all, NVD-only and CNA-only samples, and one planned ablation changes the CNA share in training. The TF-IDF baseline already scores higher on NVD than on CNA labels.
- **Small model.** 0.5 billion parameters, trained on about 4,000 severity and 2,000 ATT&CK examples. Results do not carry over to larger models or other data.
- **Public data only.** NVD and MITRE ATT&CK. The model has not seen private or internal security data and must not be given any.
- **The test set is 2025 only.** The split is by time, which is fair, but the results say nothing about CVEs of other years or about changes in writing style over time.
- **Labels are CVSS scores, not ground truth.** They are partly a judgement and come from two kinds of scorers.
- **Uneven classes and small test files.** LOW is about 2% of the cleaned CVEs, and the natural validation and test files hold few LOW examples (17 and 26 in the final files). Scores on LOW are noisy. The balanced test file helps but has only 600 examples.
- **One training seed per configuration.** Intervals from the bootstrap show test-set noise, not the noise of training.
- **Text only.** A description does not always contain what the score depends on, so some mistakes cannot be avoided.
- **ATT&CK covers the Enterprise matrix only,** and each example has one technique as the answer.
- **English only.**
- **Not for real security decisions.** The model can be confidently wrong and can answer for made-up CVE ids. See the [model card](MODEL_CARD.md).

## Reproduction

All data steps run on a laptop (8 GB RAM). Training and evaluation run on a Google Colab T4. Run commands from the project folder. Step-by-step commands, what success looks like and how to resume: [run sheet](docs/run-sheet.md).

**Seeds.** All seeds are 42: dataset building (`configs/dataset.json`), training (`seed` in every config), evaluation (`--seed`, default 42), few-shot examples, fake CVE ids, bootstrap resamples (1,000), error sample.

**Versions.**

| Where | Package versions |
|---|---|
| Laptop, data stages (read from the installed packages on 2026-12-08) | Python 3.11.6, requests 2.33.1, python-dotenv 1.2.2, datasketch 2.0.0, PyYAML 6.0.3, scikit-learn 1.8.0, matplotlib 3.10.9, numpy 2.4.4 |
| Colab T4, training and evaluation | Pending. Cell 3 of each notebook prints the versions of torch, transformers, trl, peft, bitsandbytes, datasets, accelerate and scikit-learn. They are pinned here after the first successful Colab run. |

The requirements files (`requirements-data.txt`, `requirements-train.txt`) are not pinned yet.

**Laptop (data stages)**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-data.txt
python src\collect.py
python src\clean_cves.py
python src\build_cve_dataset.py
python src\build_attack_dataset.py
python src\check_dataset_unchanged.py --compare
python src\baseline_majority.py
python src\baseline_tfidf.py
python src\make_figures.py
```

`collect.py` is slow without an NVD API key (put `NVD_API_KEY=<key>` in `.env` to be faster; never commit it). `build_cve_dataset.py` needs several GB of free RAM. Save the dataset fingerprints before a rebuild with `python src\check_dataset_unchanged.py --save`.

**Colab (training and evaluation)**: open `notebooks/colab_main_run.ipynb` (smoke test, training, evaluation, baselines), then `notebooks/colab_experiments.ipynb` (Tier 1 and Tier 2 experiments). Tokens come from Colab Secrets, never from the notebook.

## Repository structure

```
README.md                  this file
MODEL_CARD.md              draft model card (metrics Pending)
configs/                   dataset.json, smoke_test.yaml, qlora_05b.yaml, qlora_main.yaml
configs/ablations/         plan.yaml and one config per ablation run
data/raw/                  downloads (not in git)
data/processed/            dataset files and stats_*.json
docs/                      learning story, protocol, roadmap, run sheet, stage pages, charts
notebooks/                 colab_main_run.ipynb, colab_experiments.ipynb, run_on_colab.ipynb
results/                   result files (json, png, md); smoke/ holds smoke-test logs
src/collect.py             download NVD and ATT&CK data
src/clean_cves.py          clean the CVE records, write stats_clean.json
src/build_cve_dataset.py   dedup, split by date, sample, write the severity files
src/build_attack_dataset.py  build the ATT&CK files, split by group
src/check_dataset_unchanged.py  fingerprints of the dataset files
src/train.py               QLoRA training
src/evaluate.py            zero-shot, few-shot and fine-tuned evaluation
src/baseline_*.py          majority and TF-IDF baselines
src/significance.py        bootstrap intervals and paired tests
src/make_error_sample.py   30 sampled mistakes for manual sorting
src/calibration.py         expected calibration error and reliability chart
src/merge_and_check.py     merge the adapter and compare outputs
src/compare_precision.py   4-bit against fp16
src/eval_forgetting.py     ARC-Easy forgetting check
src/make_label_source_sets.py  training sets with different CNA shares
src/run_ablations.py       run the planned ablations and build the table
src/summarize_results.py   result tables
src/collect_results.py     facts with source files -> docs/resume-facts.md
src/make_figures.py        charts for the docs
src/upload_to_hub.py       optional upload of the adapter and the card
```

## License and data attributions

- **License of this code: Pending (to be chosen by the author).** No LICENSE file has been added yet.
- **NVD.** CVE data and CVSS scores come from the NVD API. This product uses the NVD API but is not endorsed or certified by the NVD. Source: [NVD terms of use](https://nvd.nist.gov/developers/terms-of-use).
- **MITRE ATT&CK.** The ATT&CK Enterprise data is used under MITRE's terms of use, which allow use for research, development and commercial purposes if the copyright notice and the license text are reproduced: "© The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation." ATT&CK® is a registered trademark of The MITRE Corporation. The license text was read in copies on other sites and the official terms page could not be loaded: to be verified by the author at [attack.mitre.org](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/).
- **Base model.** `Qwen/Qwen2.5-0.5B-Instruct` is under the Apache-2.0 license according to the front matter of its official model card (checked on 2026-12-08). The author should confirm it again before publishing.
- **ARC-Easy** (forgetting check only, downloaded at run time, not stored): `allenai/ai2_arc`, CC BY-SA 4.0 according to its dataset card.
