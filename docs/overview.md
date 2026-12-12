# Overview: the full flow on one page

From raw data to the analysis of the results. Each box names the script or file that does the step. Numbers are from the files in this repo (see the [results ledger](results-ledger.md)). Boxes marked "Planned" have not run.

Home: [README](../README.md) | Docs index: [README](README.md) | Glossary: [glossary.md](glossary.md) | Study questions: [study-questions.md](study-questions.md)

![Project flow in four rows: built (data pipeline, baselines, QLoRA run, evaluation), deep checks done, experiments done, and planned next steps (post-hoc fix, Hub upload, write-up)](images/project_flow.svg)

The picture shows what is built and measured, from the data pipeline to the seed check, and what is still planned: the post-hoc fix, the Hub upload and the write-up.

```mermaid
flowchart TD
    subgraph DATA["1. Data"]
        A1["NVD API: 148,056 CVEs (2022 to 2025)<br/>collect.py"] --> A2["clean_cves.py<br/>138,872 clean records"]
        A3["MITRE ATT&CK STIX<br/>21,822 relationships"]
    end
    subgraph SPLITS["2. Splits (no leakage)"]
        A2 --> B1["build_cve_dataset.py<br/>dedup: 122,752 left<br/>split by date"]
        B1 --> B2["severity train 7,343<br/>val 1,000 / test 1,000<br/>balanced test 600"]
        A3 --> B3["build_attack_dataset.py<br/>split by group"]
        B3 --> B4["ATT&CK train 13,139<br/>val 1,642 / test 1,642"]
    end
    subgraph TRAIN["3. Training (Colab T4)"]
        B2 --> C1["up to 1,000 per class<br/>4,000 severity"]
        B4 --> C2["2,000 ATT&CK"]
        C1 --> C3["train.py, qlora_05b.yaml<br/>4-bit NF4 base + LoRA r16<br/>loss on answers only, fp16"]
        C2 --> C3
        C3 --> C4["744 steps, 1746 s<br/>mean loss 0.5353"]
    end
    subgraph ADAPTER["4. Adapter"]
        C4 --> D1["LoRA adapter<br/>8,798,208 parameters"]
    end
    subgraph EVAL["5. Evaluation (same settings for all)"]
        B2 --> E0["Baselines<br/>always MEDIUM, TF-IDF"]
        D1 --> E1["evaluate.py: fine-tuned"]
        E2["evaluate.py: zero-shot, few-shot<br/>(base model)"]
        E1 --> E3["severity macro-F1 0.400 / 0.485<br/>ATT&CK exact 0.421"]
        E2 --> E3
        E0 --> E3
    end
    subgraph ANALYSIS["6. Analysis"]
        E3 --> F1["confusion matrices, NVD vs CNA,<br/>made-up CVE ids"]
        E3 --> F2["Tier 1 (Planned): intervals, paired test,<br/>errors, calibration, merge, 4-bit vs fp16, forgetting"]
        C3 --> F3["Tier 2 (Planned): rank, data size,<br/>label-source ablations"]
        F1 --> G["collect_results.py<br/>results ledger, model card"]
        F2 --> G
        F3 --> G
    end
```

## The steps in one line each

| Step | What happens | Where to read more |
|---|---|---|
| 1. Data | Download every CVE of 2022 to 2025 and the ATT&CK data, keep them raw, then clean the CVEs | [stage 02](stage-02-data-collection/README.md), [stage 03](stage-03-data-cleaning/README.md) |
| 2. Splits | Remove copies, split CVEs by date and ATT&CK examples by group, so the test examples are new | [stage 04](stage-04-dataset-building/README.md#why-this-works) |
| 3. Training | Store the base in 4 bits, train a LoRA adapter on the answer tokens only | [stage 05](stage-05-smoke-test/README.md#why-this-works), [stage 06](stage-06-qlora-training/README.md#why-this-works) |
| 4. Adapter | 8,798,208 trained parameters, 1.78% of the base (computed) | [stage 06](stage-06-qlora-training/README.md#why-this-works) |
| 5. Evaluation | Same test files and settings for every model and baseline; parse the answers with fixed rules | [stage 07](stage-07-evaluation/README.md#why-this-works), [protocol](evaluation-protocol.md) |
| 6. Analysis | Read the confusion matrices and the NVD/CNA split; plan the checks and ablations | [stage 07](stage-07-evaluation/README.md#what-the-results-mean), [roadmap](roadmap-advanced.md) |

## The main result in one sentence

In one run with one seed, fine-tuning lifted the 0.5B model far above its base model (severity macro-F1 0.057 to 0.400, ATT&CK exact match 0.000 to 0.421), but on severity it stayed below a TF-IDF baseline (0.448); the paired bootstrap interval of the difference (-0.076 to -0.018) is below 0.
