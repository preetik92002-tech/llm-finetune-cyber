---
base_model: Qwen/Qwen2.5-0.5B-Instruct
library_name: peft
language:
  - en
tags:
  - cybersecurity
  - qlora
  - lora
  - cve
  - mitre-attack
---

# cyber-slm (LoRA adapter)

> **Status: draft.** The numbers of the main run (one training run, one seed) are filled in from `results/*.json`. On CVE severity the adapter is **below a simple TF-IDF baseline** (see Evaluation). The Tier 1 checks are filled in. The error analysis has draft labels only, and 1 of 7 ablations is done (both Pending). The license and the Hub repository name are still `TODO`. `src/upload_to_hub.py` refuses to upload a card that still contains `TODO`.

A LoRA adapter for `Qwen/Qwen2.5-0.5B-Instruct`, fine-tuned with 4-bit QLoRA on two small cybersecurity tasks:

1. **CVE severity.** Given a CVE description, answer one of `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` (the CVSS v3 base severity).
2. **ATT&CK technique naming.** Given a description of attacker behaviour, answer the technique as `<id> <name>`, for example `T1566.001 Spearphishing Attachment`.

Code and docs: https://github.com/preetik92002-tech/llm-finetune-cyber

## Intended use

- **Intended:** defensive and educational work with **public** text. Examples: learning how CVE severity and ATT&CK labelling work, a first-pass sort of public vulnerability descriptions or public threat reports, and research on small models.
- **Input:** short English text about a public CVE, or a short description of attacker behaviour.
- **Output:** one severity label, or one ATT&CK technique id and name. A human should check it.

## Out-of-scope use

- **Do not use it for real security decisions.** It must not decide what to patch, what to accept as a risk, or how to respond to an incident. The official CVSS score and an analyst's judgement come first.
- Do not give it private, confidential or customer data. It was only tested on public data.
- Do not use it to build exploits, attack tools or instructions for attacking systems.
- Do not rely on it for CVEs from other years, other languages or other scoring versions than CVSS v3.x. It was tested on CVEs published in 2025 only.
- Do not treat a confident answer as a correct one. The model was trained to always answer with a label and it can answer for made-up ids.

## Data

| Source | What was used | Link |
|---|---|---|
| NVD (National Vulnerability Database) | CVEs published 2022 to 2025: English description, CVSS v3.x base severity (NVD score first, CNA score if NVD has none), CWE ids | https://nvd.nist.gov |
| MITRE ATT&CK Enterprise (STIX) | "uses" relationships from groups, malware and tools to techniques, with their description text | https://attack.mitre.org |

ATT&CK® is a registered trademark of The MITRE Corporation. The ATT&CK data is used under MITRE's terms of use: "© The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation." The CVE data comes from the NVD API. This product uses the NVD API but is not endorsed or certified by the NVD.

Processing (see `docs/stage-03-data-cleaning` and `docs/stage-04-dataset-building` in the repo):

- CVEs: rejected CVEs, CVEs without a v3 severity and descriptions under 30 characters were removed. HTML was stripped. Exact and near-duplicates (MinHash LSH on word 3-shingles, threshold 0.85) were removed.
- CVE split by publication date: train 2022-01-01 to 2024-09-30, validation 2024-10-01 to 2024-12-31, test 2025. Train is capped per severity class; validation and test keep the natural mix.
- ATT&CK: citations and link addresses were removed. The split is by group or software, so none appears in two splits.

Dataset sizes:

| Dataset | Train | Validation | Test |
|---|---|---|---|
| ATT&CK | 13,139 | 1,642 | 1,642 |
| Severity (files) | 7,343 (2,000 each CRITICAL, HIGH, MEDIUM; 1,343 LOW) | 1,000 | 1,000 natural, plus 600 balanced (150 per class) |
| Severity (used for training) | up to 1,000 per class, about 4,000 | not used for training | not used for training |

The ATT&CK numbers come from `data/processed/stats_attack.json`. Of the techniques in validation and test, 9 each do not appear in train. The severity numbers come from `data/processed/stats_cve.json`. CNA scores are 16.0% of the final train set but 62.1% of the natural test set (see Limitations).

## Training setup

Settings of the main run, from `configs/qlora_05b.yaml`. Source of the results: `results/train_qlora_05b_summary.json` (values from the text log, because the result json was overwritten after the run).

| Setting | Value |
|---|---|
| Base model | Qwen/Qwen2.5-0.5B-Instruct |
| Method | QLoRA: 4-bit NF4 base weights, LoRA adapters on attention and MLP projection layers |
| LoRA rank / alpha / dropout | 16 / 32 / 0.05 |
| Learning rate | 2e-4, cosine schedule, 30 warmup steps |
| Epochs | 2 |
| Max sequence length | 512 tokens (50 of 6,000 examples are longer and were cut at the end) |
| Effective batch size | 16 (4 per device x 4 accumulation) |
| Loss | On the assistant answer only |
| Training examples | 4,000 severity (up to 1,000 per class) + 2,000 ATT&CK = 6,000 |
| Seed | 42 (one run) |
| Hardware | Google Colab, Tesla T4, fp16, Python 3.13 |
| Libraries | torch 2.14.1+cu130, transformers 5.24.1, trl 1.19.0, peft 0.22.0, bitsandbytes 0.50.2, datasets 5.0.1, accelerate 1.16.0, scikit-learn 1.6.1 |
| Optimizer steps | 744 (the plan said 750; likely cause: 50 examples longer than 512 tokens lose their whole answer and are dropped; not confirmed) |
| Training time | 1746 s |
| Mean training loss | 0.5353 |

## Evaluation

Run with `src/evaluate.py` under the rules in `docs/evaluation-protocol.md` (greedy decoding, 32 new tokens, batch size 8, seed 42, 4-bit loading, the same for every model). Test files: the natural 2025 severity file (1,000), the balanced severity file (600) and the ATT&CK test file (1,642, split by group). Parsing: the first severity word or ATT&CK id in the output; outputs with none count as wrong and are reported as unparseable. One training run, one seed. Paired tests against TF-IDF are below the table. Sources: `results/zeroshot_05b.json`, `fewshot_05b.json`, `finetuned_05b.json`, `baseline_tfidf.json`.

| Metric | Zero-shot base | Few-shot base (4 examples) | This adapter | TF-IDF + logistic regression |
|---|---|---|---|---|
| Severity accuracy, natural test | 0.127 | 0.418 | 0.448 | 0.535 |
| Severity macro-F1, natural test | 0.057 | 0.250 | 0.400 | **0.448** |
| Severity macro-F1, NVD labels only (n = 379) | 0.079 | 0.295 | 0.427 | 0.493 |
| Severity macro-F1, CNA labels only (n = 621) | 0.042 | 0.181 | 0.376 | 0.397 |
| Severity accuracy, balanced test | 0.252 | 0.333 | 0.483 | 0.552 |
| Severity macro-F1, balanced test | 0.104 | 0.277 | 0.485 | **0.549** |
| Severity macro-F1, NVD labels only (n = 218) | 0.140 | 0.329 | 0.520 | 0.638 |
| Severity macro-F1, CNA labels only (n = 382) | 0.078 | 0.203 | 0.454 | 0.490 |
| Severity unparseable outputs, natural / balanced | 4 / 3 | 4 / 2 | 3 / 1 | none |
| ATT&CK exact-match accuracy | 0.000 | 0.000 | 0.421 | not applicable |
| ATT&CK parent-technique accuracy | 0.000 | 0.000 | 0.572 | not applicable |
| ATT&CK unparseable outputs (of 1,642) | 1,642 | 17 | 0 | not applicable |
| ATT&CK predicted ids not in the project's data | 0 | 1,617 | 45 | not applicable |
| Made-up CVE ids answered with a severity (of 50) | 50 | 50 | 50 | not applicable |

Observations (not conclusions):

- The adapter is clearly above the base model, with or without examples, on severity, and it is the only model that names ATT&CK techniques.
- **On severity the adapter is below the TF-IDF baseline on both test files.** One run and one seed. The paired bootstrap interval of the macro-F1 difference excludes 0 for all labels and NVD labels, and includes 0 for CNA labels.
- The gap between NVD-labelled and CNA-labelled test examples is smaller for the adapter than for TF-IDF (macro-F1 on the natural file: 0.427 and 0.376, against 0.493 and 0.397). One run, one seed.
- On the natural test file the adapter answered LOW 181 times for 26 true LOW examples (17 right). A possible reason is the class-balanced training set; not tested.
- 45 of the 1,642 ATT&CK ids it predicted do not appear in the project's data. Whether they are invented or real techniques that the data does not hold was not checked.
- Fine-tuning did not change the behaviour on made-up CVE ids: all three models gave a severity for 50 of 50.

Checks after the main evaluation (sources in `docs/results-ledger.md`):

| Check | Result |
|---|---|
| Paired test against TF-IDF, macro-F1 difference [95% bootstrap interval] | natural all -0.047 [-0.076, -0.018]; natural NVD -0.066 [-0.111, -0.020]; natural CNA -0.021 [-0.063, 0.016]; balanced all -0.064 [-0.100, -0.027]; balanced NVD -0.118 [-0.190, -0.042]; balanced CNA -0.036 [-0.080, 0.007] |
| McNemar exact test on accuracy, natural all | p = 3.7e-08 (adapter right where TF-IDF is wrong: 81; the other way: 168) |
| Calibration (ECE, 10 bins) | 0.141 natural, 0.119 balanced. Overconfident: mean confidence 0.590 against accuracy 0.449 (natural) |
| Forgetting check, 300 ARC-Easy questions | base 0.640, adapter 0.637, McNemar p = 1.0 (no clear change) |
| Merged into the fp16 base, 200 examples | 196 of 200 identical; accuracy 0.455 (adapter) and 0.435 (merged) |
| 4-bit against fp16 inference, 300 examples | accuracy 0.453 against 0.440, peak GPU memory 1,874 MB against 2,404 MB |
| Trainable parameters | 8,798,208 (1.75% of base + adapter) |

Pending: the review of the draft categories of 30 sampled mistakes (draft counts: adjacent 11, text_too_vague 8, far 4, other 4, cna_style 3), and the training time of the six new ablation runs. The ablations have metrics for 7 of 7 runs (1 epoch, one seed each): severity macro-F1 on the natural test between 0.285 and 0.383, ATT&CK exact match between 0.066 and 0.270. Differences of a few thousandths may be noise. See `docs/stage-08-ablations/README.md`. Plans: `docs/roadmap-advanced.md`.

## Bias and label noise

- **Two kinds of scorers.** A CVE score comes from the NVD analysts or from the CNA (often the vendor). The two can follow different habits. In this project the CNA share is 16.0% of the final train set and 62.1% of the natural test set. The model may learn the style of one scorer. Per-source metrics (NVD only, CNA only) are reported to show it.
- **The label is a judgement.** CVSS scoring involves choices, so two analysts can give different severities to the same text. Some "mistakes" of the model may be disagreements about the label. A manual review of 30 sampled mistakes is planned (`docs/error-analysis-template.md`) and has not been done yet.
- **Vendor and product coverage.** The data holds the CVEs that exist in the NVD, so popular vendors and products appear more often. Nothing was done to balance this.
- **Selection.** CVEs without a CVSS v3 score and rejected CVEs were removed. Near-duplicate descriptions were removed (threshold 0.85), so templated advisories are under-represented.
- **Class imbalance.** LOW is about 2% of the cleaned CVEs. The training set is capped per class, and the balanced test file has 150 per class, so reported scores depend on which test file is used.
- **ATT&CK text.** The examples are MITRE's descriptions of how groups and software use techniques. They are short and uneven across groups.

## Limitations

- On severity the adapter scored below a simple TF-IDF baseline in the main run (one seed). The paired interval of the macro-F1 difference is below 0 for all labels and NVD labels on both test files. Do not choose it over TF-IDF for severity.
- The adapter is overconfident (ECE 0.141 on the natural test file). Do not read its confidence as the chance of being right.
- Labels are CVSS scores, which are partly a judgement and can differ between NVD and CNAs. The model learns those labels, not the truth about a flaw.
- A CVE description does not always contain what the score is based on, so some severity errors cannot be avoided from text alone.
- The label source shifts between splits: CNA scores are 16.0% of the final train set but 62.1% of the natural test set. A lower test score may come from this shift and not from the model. Per-source metrics (NVD only, CNA only) are reported next to the overall ones.
- The natural validation and test sets hold only 17 and 26 LOW examples, so LOW scores there are noisy. The balanced test set has 150 per class.
- CVEs without a v3 score were dropped, which may bias the data.
- The model was trained to always answer with a label. It gave a severity for all 50 made-up CVE ids, and 45 of the 1,642 ATT&CK ids it predicted are not in the project's data.
- ATT&CK covers the Enterprise matrix only. Each example has a single technique as the answer, while real behaviour often matches several.
- Technique ids and names in the answers can be wrong or outdated as ATT&CK changes between versions.
- Small model (0.5B parameters) and a small, partly capped training set. Results on other data, languages or newer CVEs may differ.
- One training run (one seed) per configuration. The test files are small (1,000 and 600 severity examples), so differences of a few points can be noise. Intervals are given where they were computed.
- Tested on CVEs published in 2025 only.
- English only.

## How to use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = "Qwen/Qwen2.5-0.5B-Instruct"
tokenizer = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, device_map="auto")
model = PeftModel.from_pretrained(model, "TODO-your-hf-username/TODO-repo-name")

messages = [
    {"role": "system", "content": "You are a cybersecurity analyst. Given a CVE description, classify its CVSS v3 base severity as one of: CRITICAL, HIGH, MEDIUM, LOW."},
    {"role": "user", "content": "CVE description: <paste a public CVE description>"},
]
inputs = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(model.device)
output = model.generate(**inputs, max_new_tokens=16, do_sample=False)
print(tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

## License

- Adapter and code license: **TODO (Pending): to be chosen by the author.** The upload script stops while this `TODO` is here.
- Base model `Qwen/Qwen2.5-0.5B-Instruct`: Apache-2.0 according to the front matter of its official model card (checked on 2026-12-08). The author should confirm it again before publishing.
- Data: NVD (see the notice above) and MITRE ATT&CK (see the notice above).
