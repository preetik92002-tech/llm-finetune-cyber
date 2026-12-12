# Run sheet

A short copy-and-paste guide for the next runs. It has three parts: the laptop part, the Colab part, and what to do afterwards.

Home: [README](../README.md) | Docs index: [README](README.md) | Errors: [errors-and-fixes.md](errors-and-fixes.md)

> Update rule: when a command or a step changes, change this page in the same commit.

## 1. Run on the laptop

Run these in PowerShell, in the project folder. The goal is to rebuild the cleaning stats and to prove that the dataset files did not change.

### 1.1 Files that git should not track

`git ls-files data/processed` (checked on this project) lists the 7 dataset files, the 3 stats files and `.gitkeep`. It does not list `cves_clean.jsonl` or `stats.json`, so git does not track them, and `.gitignore` now lists both so that they stay untracked. No `git rm` is needed.

If that ever changes (the check shows one of them), stop tracking it without deleting it from the disk:

```
git rm --cached data/processed/cves_clean.jsonl
git rm --cached data/processed/stats.json
```

The old `data/processed/stats.json` is a leftover from before the stats files were split. You can delete it from the disk:

```
Remove-Item data\processed\stats.json
```

Move the smoke test log next to the other smoke results (a plain move; commit it yourself):

```
git mv notebooks/smoke_test_log.txt results/smoke/smoke_test_log.txt
```

Run `mkdir results\smoke` first if the folder does not exist yet.

### 1.2 Save the dataset fingerprints before the rebuild

```
python src\check_dataset_unchanged.py --save
```

This saves the line counts and SHA-256 hashes of the 7 dataset files, and a copy of the files, in `data\backup\` (git ignores this folder). It refuses to run twice, so the first backup is never replaced by accident.

### 1.3 Rebuild

```
python src\clean_cves.py
python src\build_cve_dataset.py
python src\build_attack_dataset.py
```

Success looks like:
- `clean_cves.py` prints the funnel, and it writes `data/processed/stats_clean.json` itself. The funnel now has a step "severity is not NONE".
- The two builders print their step counts without an error.

**Close other programs before running `build_cve_dataset.py`** (browsers use the most memory). Its near-duplicate step keeps a MinHash index of about 131,000 records in memory and needs several GB of free RAM. On 2026-12-08 a re-run stopped with `MemoryError` in that step while other programs were open.

Status of the data files: the files in `data/processed/` come from an earlier successful build on this laptop. The re-run on 2026-12-08 was skipped, not fixed. `--compare` showed all 7 dataset files unchanged. A later re-run is only an optional reproducibility check.

If `python` stops with `OpenBLAS error: Memory allocation still failed`, run `$env:OPENBLAS_NUM_THREADS = "1"` first in the same PowerShell window. It lowers the memory that the maths library asks for.

### 1.4 Compare

```
python src\check_dataset_unchanged.py --compare
```

Success looks like: every line says `SAME` and the last line says `All files are the same as before.`

If a line says `CHANGED`, do not train or evaluate yet. The splits are different from the earlier ones. Your earlier files are in `data\backup\processed\`. To go back to them:

```
Copy-Item data\backup\processed\*.jsonl data\processed\ -Force
```

Paste back: the whole output of the `--compare` command, and the funnel printed by `clean_cves.py`.

### 1.5 Charts

```
python src\make_figures.py
```

It redraws the charts in `docs/images/` from the stats files. A chart whose input file is missing is skipped.

## 2. Run on Colab

Open `notebooks/colab_main_run.ipynb` in Colab and choose a T4 GPU runtime. Run the cells from top to bottom. Each cell has a note above it with what it does, what success looks like and what to paste back.

| Cell | Job | Paste back |
|---|---|---|
| 1 | GPU check. Stop if it is not a Tesla T4. | Nothing |
| 2 | Clone the repo, or `git pull` if the folder exists. Checks the data files. | The 3 commit lines |
| 3 | Install `requirements-train.txt`. Click "Restart session" if Colab asks. | The versions line |
| 4 | Load `HF_TOKEN` from Colab Secrets (optional). W&B stays off. | Nothing |
| 5, 5b | Mount Drive, set the output folder and the shared evaluation settings. | Nothing |
| 6 | 10-step test of `configs/qlora_05b.yaml`. | The printed lines: length check, task mix, plan, time estimate |
| 7 | Full training. A checkpoint is saved to Drive every 100 steps. | The last 15 lines and the time estimate |
| 8 | Resume after a disconnect. | The `Resuming from` line |
| 9a, 9b | Evaluate zero-shot and few-shot (4 examples), on both severity test files and the ATT&CK test file. | The summary lines and any `WARNING` block |
| 9b2 (optional) | Upload `adapter_config.json` and `adapter_model.safetensors` if the adapter is not in Drive. Prints the size of each file. | The two file sizes |
| 9c | Evaluate the fine-tuned model. First checks that the adapter folder holds both adapter files, and stops with a message if not. | The summary lines and any `WARNING` block |
| 10 | Majority and TF-IDF baselines. | The printed lines |
| 11 | Copy results and logs to Drive, make and download `results_download.zip`. | Nothing |
| 12 | Print the final tables. | The whole output |

### Do not run the resume cell after a finished run

Cell 8 (resume) is only for a run that stopped before it finished. If you run it after the training has finished, `train.py` now prints that the run is complete and changes nothing. Before this fix, such a run overwrote `results/train_qlora_05b.json` with a run time of 0.0047 s and a loss of 0 ([E23](errors-and-fixes.md#e23)). A cell that says "resume" is only needed after a disconnect, and the check is simple: look at the last lines of the training output. If they say `Adapter saved to ...`, the run is finished.

### How to resume after a disconnect

1. Open the notebook again.
2. Run cells 2, 4, 5 and 5b. Do not run cell 7 again.
3. Run cell 8 (resume). It continues from the newest checkpoint on Drive.

Use the same config and the same data files as the first run. If the files in `data/processed/` changed in between, start a new run instead.

### Common errors

| What you see | Cause | Fix |
|---|---|---|
| `STOP: this is not a Tesla T4` | Another GPU or none was given | Change the runtime to T4 GPU and start again |
| `AssertionError: ... is missing or empty` in cell 2 | A data file is not on GitHub | Push the file from the laptop, then run cell 2 again |
| `The severity files have no 'meta' field` | Old severity files on GitHub | Rebuild on the laptop (part 1), push, run cell 2 again |
| `CUDA out of memory` in cell 6 or 7 | Batch is too big for the T4 | Set `per_device_train_batch_size: 2` and `gradient_accumulation_steps: 8` in `configs/qlora_05b.yaml` (the same 16 examples per step), push and pull |
| `Model mismatch. The adapter was trained on ...` in cell 9c | `BASE_MODEL` is not the model of the adapter | Use the model named in the message |
| `No checkpoint found` in cell 8 | The Drive folder is empty or `OUTPUT_DIR` changed | Check that `OUTPUT_DIR` in cell 5 is the same as in the first run |
| More than half of the outputs are unparseable | The model does not answer in the expected format | Read the 3 raw outputs in the `WARNING` block and paste them back |
| Loss is `nan` in the first steps | The fp16 loss scaler skips a few early steps | Normal if it goes away after a few steps. Paste back the loss lines if it stays |

## 3. After Colab

1. Download `results_download.zip` (cell 11 does it) or take it from the Drive folder.
2. Unzip it into the project folder on the laptop. It adds `results/` and `logs/`.
3. Paste the cell outputs back. The docs are updated only from real outputs.
4. Run `python src\make_figures.py` to draw the training loss and evaluation charts.

Files to commit after Colab: the files in `results/` (json, png, md) and `results/smoke/`. Do not commit the adapter, the checkpoints, `logs/`, `results_download.zip` or `data/backup/`.

## 4. Experiments (Tier 1 and Tier 2)

Do this only after the main run and the main evaluation are finished. The plan, the hypotheses and what each result would show are in [roadmap-advanced.md](roadmap-advanced.md). The commands run from `notebooks/colab_experiments.ipynb`. The main notebook `colab_main_run.ipynb` is not changed.

**Important: the predictions of the main evaluation have no CVE ids.** The paired test, the error sample and the calibration need them. A new evaluation run is needed. You have two choices.

| Choice | What you run | Time | What you get | What you give up |
|---|---|---|---|---|
| A. Only the fine-tuned model (recommended) | Cell 1.2 (severity files only, with label probabilities) | Less than the 18 minutes of the three full evaluations, because it skips the two base models and the ATT&CK file. The exact time is unknown until measured. | Answers with ids for the fine-tuned model. TF-IDF already has ids in `results/baseline_tfidf_predictions.jsonl`. So the paired test fine-tuned against TF-IDF, the error sample and the calibration all work. | A paired test of the fine-tuned model against the zero-shot or few-shot model. You can still compare them by their scores, but not with a paired test. |
| B. All three models | Cell 1.2 and the optional cell 1.2b (about 18 minutes in total for the three evaluations of the main run, less if only the severity files are run) | Longer | Ids for all three. Paired tests of the fine-tuned model against both base models. | More Colab time for a comparison that is less important than the one against TF-IDF. |

In simple words: the question that matters most is "is the fine-tuned model really worse than TF-IDF, or is it noise?". Choice A answers that. Choice B also lets you test "is the fine-tuned model really better than the base models?". The scores already show a large gap to the base models, so that test is optional. Either way, the new run goes to separate files (`finetuned_05b_probs`, `zeroshot_05b_ids`, `fewshot_05b_ids`). The main results are not replaced. The new accuracy and macro-F1 of the fine-tuned model should equal the main evaluation (natural test: 0.448 and 0.400; balanced test: 0.483 and 0.485). A difference of a few examples is possible. A bigger difference must be reported.

**On the laptop, before Colab (once):**

```
python src\baseline_tfidf.py
```

It writes `results/baseline_tfidf_predictions.jsonl` (one line per test example, with the CVE id). The paired test needs this file in the repository. The numbers in `results/baseline_tfidf.json` stay the same if the package versions are the same.

**On Colab:** open `notebooks/colab_experiments.ipynb`. **Do not use Run all.** Cells 0.1 to 0.4 are the setup (GPU check, clone or pull, install, adapter and shared settings). Drive is used only to read the adapter: nothing is written to Drive. Logs, ablation adapters and results stay in `/content` (`/content/logs`, `/content/ablations`, `results/`), so download the zip at the end of each part. Cell 0.4 uses the adapter in `/content/drive/MyDrive/cyber-slm/qlora_05b` if it holds both adapter files, and otherwise `/content/qlora_05b`, which cell 0.4b fills from your upload. They stop with a clear message if the adapter folder does not hold both `adapter_config.json` and `adapter_model.safetensors`, or if the adapter was trained on another base model. Cell 0.4b (optional) uploads the two files if Drive is full or not mounted. No cell creates an adapter or a config file.

| Cell | Job | Paste back |
|---|---|---|
| 1.1 | Make sure the TF-IDF predictions file exists (CPU) | Printed lines |
| 1.2 | Fine-tuned model on both severity test files, with CVE ids and label probabilities. A check stops the notebook if an answer has no id. | Summary lines. Tell me if they differ from the main evaluation. |
| 1.2b (optional) | The two base models with ids (severity only) | Summary lines |
| 1.3 | Bootstrap intervals and paired tests against TF-IDF (CPU) | All printed lines |
| 1.4 | Per-class F1 and confusion matrices | The per-class table |
| 1.5 | 30 sampled mistakes to a CSV | Printed lines. Then sort the CSV by hand. |
| 1.6 | Merge the adapter and compare outputs | Printed lines |
| 1.7 | 4-bit against fp16 | Printed lines |
| 1.8 | Forgetting check on ARC-Easy | The printed line |
| 1.9 | Calibration | Printed lines |
| 1.9b | Probabilities of the fine-tuned model on the **validation** file (never a test file), zipped as `val_probs.zip` and downloaded. Needed by `src/posthoc_correction.py`. | The last 10 lines |
| 1.10 | Save the Tier 1 results (zip download, nothing copied to Drive) | Nothing |
| 2.1 to 2.4 | Label-source sets, plan, ablation runs (`RUN_NAMES`), table and charts | The last 20 lines of 2.3 and the table of 2.4 |
| 2.5 | Results ledger, save the Tier 2 results (zip download, nothing copied to Drive) | The ledger table |

Time: every experiment is "unknown until measured". Plan one or two per 2-hour session. If the session disconnects, `/content` is gone: run cells 0.2, 0.4 (or 0.4b) again, and a training run starts from the beginning, because its checkpoints were in `/content/ablations`.

**Cells that are already done (do not run them again).** Each has its result file in `results/`:

| Cells | Result file |
|---|---|
| 1.1 | `results/baseline_tfidf_predictions.jsonl` |
| 1.2, 1.2b | `results/finetuned_05b_probs.json`, `results/zeroshot_05b_ids.json`, `results/fewshot_05b_ids.json` |
| 1.3 | `results/significance_finetuned_vs_tfidf.json` |
| 1.4 | Display only (reads existing results). Nothing to run. |
| 1.5 | `results/error_analysis_finetuned_05b_severity_test.csv` (the draft labels are Pending your review) |
| 1.6, 1.7, 1.8, 1.9 | `results/merge_check.json`, `results/precision_compare.json`, `results/forgetting_arc_easy.json`, `results/calibration_finetuned_05b.json` |
| 2.1 to 2.4, 2.4b, 2.4c | `results/abl_*.json`, `results/ablations.md`, `results/abl_natural_mix.json`, `results/abl_r16_n1000_seed43.json`, `results/abl_r16_n1000_seed44.json` |

**Cells still needed:** 0.1 to 0.4 (and 0.4b if the adapter is not in Drive), then **1.9b**. Cell 1.11 was run once with a placeholder adapter folder, so its adapter-folder part is Pending ([E29](errors-and-fixes.md#e29)); the result file `results/finetuned_05b_val_probs_predictions.jsonl` does not exist yet.

**After Colab, on the laptop:**

1. Unzip `results_experiments_tier1.zip` or `results_experiments_tier2.zip` into the project folder.
2. Run `python src\collect_results.py --write docs/results-ledger.md` and read the changes.
3. Fill the matching rows of [experiment-log.md](experiment-log.md) and add a journal entry. Do this only from the real result files.
4. Commit `results/` and the docs. Do not commit `logs/`, the zips, `outputs/` or `data/processed/ablation/`.

Common errors of this part:

| What you see | Cause | Fix |
|---|---|---|
| `has predictions without an 'id'` (cell 1.3) | The predictions file comes from an evaluation run before the id was saved | Run cell 1.2 again |
| `The first tokens of the four labels are not all different` | The tokenizer gives two labels the same first token | Calibration cannot use this tokenizer. Tell me the message. |
| `has no label_probs` (cell 1.9) | The evaluation was run without `--save-label-probs` | Run cell 1.2 |
| `The adapter folder ... is not complete: ...` (cell 0.4, or cell 9c in the main notebook) | One of the two adapter files is missing or empty, the main run is not finished, or `ADAPTER` is wrong ([E29](errors-and-fixes.md#e29)) | Check the Drive folder of the main run, or upload the two files with cell 0.4b (cell 9b2 in the main notebook) |
| `Not enough examples: class ..., source ...` (cell 2.1) | A class has too few examples of one label source | Lower `--per-class` or the CNA share, and tell me |
| ARC-Easy download fails (cell 1.8) | No internet access or a Hub outage | Run the cell again later |
