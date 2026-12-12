# Journal: how I am learning LLM fine-tuning

This is the story of the project, one entry per work session, oldest first. I write it for myself and for other beginners. Every number comes from a file in this repo (see [metrics.md](metrics.md)). Where something has not run yet, I say "Pending".

Home: [README](../README.md) | Docs index: [README](README.md) | Errors: [errors-and-fixes.md](errors-and-fixes.md)

> Update rule: after every change to code or data, add an entry here and update the affected docs.

Times come from my git history. I did not record the exact time of events that have no commit.

---

## Session 1: Project skeleton and the first collector

Commit: `b15056c` (2026-11-26 02:21); first commit `0976962` on 2026-11-25.

**Goal.** Make a project structure and download the raw data: CVEs from the NVD (2022 to 2025) and the MITRE ATT&CK file.

**What I tried.** I created the folders (`configs`, `data/raw`, `data/processed`, `src`, `notebooks`, `results`), a `.gitignore` for raw data, model weights and `.env`, and `src/collect.py`. The collector cuts each year into windows of at most 120 days (an NVD rule) and reads 2000 CVEs per page.

**What went wrong.**
- I ran my first commands from the wrong folder and got "No such file or directory" ([E01](errors-and-fixes.md#e01)).
- My first collector saved only a short summary of each CVE (id, description, severity). The cleaner later needed the CVSS source, the CWE ids and the rejected status, which were gone ([E02](errors-and-fixes.md#e02)).

**How I found the cause.** For E01 the error named a file that existed in the project root, so the folder had to be wrong. For E02 I looked at what the cleaner needed and compared it with what I had saved.

**What fixed it.** `cd` into the project root. A collector that saves the full NVD record and streams it to disk page by page (low memory on an 8 GB laptop).

**What I learned.** Save raw data in full. Decide what later stages need first. See [stage 02](stage-02-data-collection/README.md).

---

## Session 2: Cleaning the CVEs

Commit: `2d83b40` (02:34).

**Goal.** Turn the raw NVD files into one clean file: id, date, English description, CVSS v3 severity and score, source of the score, CWE ids.

**What I tried.** I wrote `src/clean_cves.py`. It reads one year at a time, drops rejected CVEs, drops CVEs with no CVSS v3 severity, drops very short descriptions and strips HTML. It prefers the NVD score and falls back to the CNA score, and it records which one was used.

**What went wrong.** I ran the cleaner before the download had finished. It printed "missing, skipping" and wrote empty outputs ([E08](errors-and-fixes.md#e08)).

**How I found the cause.** The printed message named the missing files, and `data/raw` had no finished yearly file.

**What fixed it.** I waited for the download and ran the cleaner again. From the full data it read 148,056 records and kept 138,874.

**What I learned.** Run stages in order and look at each stage's output. The funnel also showed me the data: 6,064 rejected CVEs, 3,101 more with no v3 severity and 17 with a very short description. And the labels are very uneven: LOW is 2.0% of the records. See [stage 03](stage-03-data-cleaning/README.md).

---

## Session 3: Building the datasets

Commits: `6d59d79` (02:37), `78e31f1` (02:38), `08c3d91` (02:58).

**Goal.** Make train, validation and test files in chat format for two tasks: CVE severity, and ATT&CK technique naming.

**What I tried.**
- CVE: normalize text and drop exact duplicates, then drop near-duplicates with MinHash LSH. Split by date (train until 2024-09-30, validation in Q4 2024, test 2025). Cap each severity class in train.
- ATT&CK: take "uses" relationships (group, malware or tool to technique) that have a description, remove citations and links, drop duplicates, and split by group or software.

**What went wrong.**
- The ATT&CK script wrote into the same `stats.json` as the CVE script, so one overwrote the other ([E11](errors-and-fixes.md#e11)).
- The dataset builder stopped with `ModuleNotFoundError: No module named 'datasketch'` ([E07](errors-and-fixes.md#e07)).
- I ran the CVE builder on an empty input, so every CVE count in its stats is 0.

**How I found the cause.** I opened the stats file and saw the missing section. For the empty counts I checked the input: `cves_clean.jsonl` was 0 bytes at that time.

**What fixed it.** Separate stats files (`stats_cve.json`, `stats_attack.json`), and installing the requirements. The ATT&CK dataset worked: 16,423 examples, split 13,139 / 1,642 / 1,642.

**What I learned.** Splitting by time (CVEs) and by group (ATT&CK) is how I keep test data from leaking into training. See [stage 04](stage-04-dataset-building/README.md). The first CVE run was on empty input. I re-ran the builder on the full cleaned data later (session 7).

---

## Session 4: The docs learning path

Commits: `3644303` (02:58), `031ce41` (03:03).

**What I tried.** A docs folder with a glossary and ten stage pages, so I can learn as I go.

**What went wrong.** My `README.md` looked garbled on GitHub ([E12](errors-and-fixes.md#e12)).

**How I found the cause and fixed it.** The garbled text had a space between every letter, which is typical for a file saved as UTF-16. I saved it again as UTF-8.

**What I learned.** Check the encoding of text files.

---

## Session 5: Training, evaluation and ablation scripts

Commits: `ce10b85` (03:05), `cb97658` (03:06), `40c2c41` (03:09), `780209d` (03:12), `e68c9d1` (03:17), `afb125f` (03:21).

**Goal.** Write the code for the later stages before I have a GPU: a smoke test, QLoRA training, evaluation, ablations and a model card.

**What I tried.** `src/train.py` (4-bit QLoRA with TRL and PEFT, loss only on the assistant answer), `src/evaluate.py` (zero-shot, few-shot and fine-tuned modes, accuracy, macro-F1, confusion matrix, ATT&CK exact and parent-technique accuracy, and a hallucination check with made-up CVE ids), `src/run_ablations.py`, a model card draft and an upload script.

**What went wrong.**
- On my laptop these scripts failed with `ModuleNotFoundError` for `peft` and `datasets` ([E09](errors-and-fixes.md#e09)).
- `run_ablations.py` wrote a results table and an empty plot even though no run had worked ([E10](errors-and-fixes.md#e10)).

**How I found the cause.** The laptop has no GPU, so training belongs on Google Colab. The empty table was a script that always wrote its report.

**What fixed it.** I split the packages into `requirements-data.txt` (laptop) and `requirements-train.txt` (Colab, no `torch` because Colab has it). I deleted the placeholder table and plot, and the script now writes nothing when no run has results.

**What I learned.** Plan where each stage runs. Never publish a table of placeholders. None of this training code has run yet, so there are no results: all training and evaluation numbers are Pending.

---

## Session 6: The NVD download fights back

Commits: `cb901ef` (03:30) and `91c012b` (12:47, the same fix committed again).

**Goal.** Finish the real download of all four years.

**What went wrong.**
- NVD answered HTTP 404 while `curl` with the same URL answered 200 ([E03](errors-and-fixes.md#e03)).
- Rate limits: HTTP 429 ([E04](errors-and-fixes.md#e04)).
- A `.part` file was left behind and a file was locked, because two collectors were running at once ([E05](errors-and-fixes.md#e05)).
- `nvd_cves_2022.json` could not be read: `JSONDecodeError` at char 12,065,647 ([E06](errors-and-fixes.md#e06)). I think the two parallel runs caused it, but I could not prove it.
- While debugging, a secret showed on my screen ([E13](errors-and-fixes.md#e13)).

**How I found the cause.** For the 404 I repeated the request with `curl`, first with the header and then without it. It worked without. My `.env` held a placeholder key, and the script had sent it as a real `apiKey` header. For the corrupt file I looked at which processes were running when it was written.

**What fixed it.**
- `clean_api_key()`: an empty or placeholder value means no key, and no header is sent.
- On any 404 the script prints the URL, the header names (never the values) and the response body.
- Retry with exponential backoff.
- Write to a `.part` file and rename it only when complete, and run one collector at a time.
- Validate every yearly file after download, and again before skipping it. All four pass: 26,431, 30,949, 40,704 and 49,972 CVEs.
- For the exposed secret: I revoked it and changed my habits (see the lesson).

**What I learned.** Compare a failing request with a working one. Never print or paste secrets. Use `.env` on my computer and Colab Secrets in the cloud, and revoke anything that was exposed.

---

## Session 7: Looking at the data, and the NONE class

Commit: `f004ff8` (14:45).

**Goal.** Understand the labels before training.

**What I found.** From the cleaned data (138,874 records): CRITICAL 19,911 (14.3%), HIGH 51,750 (37.3%), MEDIUM 64,383 (46.4%), LOW 2,828 (2.0%), and NONE 2. LOW is rare, so a model that never says LOW would still look good on plain accuracy. The score source is mixed too: 90,275 labels come from the NVD and 48,599 from a CNA.

**What I changed.**
- Drop the 2 NONE records, so only LOW, MEDIUM, HIGH and CRITICAL remain.
- Add a class-balanced test file with up to 150 examples per class next to the natural test file.
- Write per-split class counts and the NVD vs CNA counts into `stats_cve.json`.

**The re-run.** I ran the builder again on the full cleaned data (`stats_cve.json`, 2026-11-26 14:52 by file time).
- 138,874 records loaded, 2 NONE dropped, 7,546 exact and 8,574 near-duplicates removed, 122,752 left.
- Splits before sampling: train 72,517, validation 9,378, test 40,857. The train-leak check removed 0.
- Final files: train 7,343 (2,000 each of CRITICAL, HIGH, MEDIUM and 1,343 LOW), validation 1,000, natural test 1,000, balanced test 600.
- The natural validation and test files hold only 17 and 26 LOW examples.

**What surprised me.** The label source shifts with time. Final train has 6,170 NVD and 1,173 CNA labels (84.0% NVD). The natural test file has 379 NVD and 621 CNA labels (62.1% CNA). The model will learn mostly from NVD-style labels and be tested mostly on CNA-style ones. I have not found out why the mix shifts.

**What I learned.** I will report macro-F1 next to accuracy, because it treats every class equally, and I will look at NVD and CNA test examples separately. The ATT&CK dataset was rebuilt at the same time and has the same counts as before. The cleaner was not re-run, so its stats file still shows the earlier run without the NONE step.

---

## Session 8: Redesigning the documentation

**Goal.** Make the docs a living story: every claim backed by a file, every pending result marked "Pending".

**What I did.** Rewrote the root README and all stage pages; added this journal, [errors-and-fixes.md](errors-and-fixes.md), [metrics.md](metrics.md) and `src/make_figures.py`, which draws the charts in `docs/images/` from the stats files. I also made `clean_cves.py` write `data/processed/stats_clean.json`, so the funnel numbers have a file behind them. `collect.py` got the file check from E06.

**A note on provenance.** The current `stats_clean.json` was filled by hand from the console output of my earlier cleaning run, because that run did not write a stats file. I re-counted the severity and source numbers from `cves_clean.jsonl` and they match. Running `clean_cves.py` again replaces the file with script-written numbers.

**What I learned.** Docs rot unless updating them is a rule. The rule now sits at the top of [docs/README.md](README.md).

---

## Next

- Re-run `clean_cves.py` so `stats_clean.json` is written by the script and includes the NONE step.
- Understand the NVD/CNA shift in the labels.
- Smoke test on Colab ([stage 05](stage-05-smoke-test/README.md)), then the main run.

---

## Session 9: Evaluation per label source

**Goal.** Make the label-source shift from session 7 visible in the evaluation, so I can tell a weak model from a weak match between train and test labels.

**What I changed.**
- `build_cve_dataset.py` now writes a separate `meta` field (`id` and `cvss_source`) on every severity line, next to the unchanged chat `messages`. `train.py` reads only `messages`, so training is not affected.
- `evaluate.py` now reports every severity metric three times: all samples, NVD labels only and CNA labels only, each with its sample count. The result JSON keeps the all-samples numbers under `severity` and adds `severity_by_source`.

**What I tested.** On a small made-up set, the three groups gave the counts and scores I computed by hand. A test file without `meta` gives empty NVD and CNA groups and a note, with no crash. I did not run the model.

**What is still open.** The current `severity_*.jsonl` files were written before this change and have no `meta`. I have to run `python src\build_cve_dataset.py` again. The seed is unchanged, so the sampled examples should stay the same. All per-source scores are Pending until an evaluation runs on Colab.

**What I learned.** Keep extra information next to the model input, not inside it. Then the same file serves training and analysis.

---

## Session 10: Documentation refresh from the stats files

**Goal.** Make every data number in the docs match `data/processed/stats_cve.json` and `stats_attack.json`, and write down what the numbers taught me.

**What I did.** Re-read both stats files, checked [metrics.md](metrics.md) and the data stage pages against them, regenerated the charts with `python src/make_figures.py`, and added the entries [E14](errors-and-fixes.md#e14), [E15](errors-and-fixes.md#e15) and [E16](errors-and-fixes.md#e16). The ATT&CK numbers were unchanged: 16,423 examples, split 13,139 / 1,642 / 1,642.

**What the numbers say.**
- **The NONE class (E14).** Only 2 records had severity NONE, and both had CNA scores. Dropping them took the loaded count from 138,874 to 138,872.
- **The near-duplicate step (E15).** Exact dedup removed 7,546 records and near-dedup removed 8,574 more, leaving 122,752. The leak check removed 0, because the near-dedup step had already removed copies across splits.
- **The interrupted first run (E16).** After the first download run, `data/raw/` held only an empty `.part` file for 2022, so the stages after it had nothing to read. This is the same family of problem as E05, E06 and E08.
- **The label-source shift.** The share of CNA labels is 16.0% in final train (1,173 of 7,343), 50.4% in validation and 62.1% in the natural test file (621 of 1,000). Before sampling it is 15.0% in train and 61.7% in test. I added this as a limitation in the root README, stages 03 and 04 and the model card. I have not checked why the mix shifts.

**What I learned.** Reading the stats file line by line found a problem (the shift) that the totals hid. The filters need their class counts checked, not only their record counts.

**Still open.** Re-run `clean_cves.py` so its stats file is script-written and includes the NONE step. Re-run `build_cve_dataset.py` to add the `meta` field to the severity files. All model results are Pending.

---

## Session 11: First Colab T4 run fails on bf16

**What happened.** The first backward pass on a Colab T4 stopped with "gemm input type BFloat16 and output type float is only supported for CUDA devices with compute capability 8.0 or higher", raised from `trl/kernels/chunked_logprob.py` ([E17](errors-and-fixes.md#e17)).

**How I found the cause.** The message names compute capability 8.0, and a T4 has 7.5. In `train.py` I had chosen bf16 with `torch.cuda.is_bf16_supported()`. That call can answer True on older GPUs because bf16 can be emulated, and the emulated path fails in some kernels.

**What fixed it.** `train.py` now reads the GPU's compute capability: below 8 it uses fp16 everywhere (model dtype, 4-bit compute dtype, trainer flags), otherwise bf16. It prints the choice at the start. It also passes `loss_type="nll"` and uses `dtype` instead of the deprecated `torch_dtype`. `evaluate.py` got the same rule. The two YAML configs had no bf16 setting.

**What I checked.** The code compiles, `SFTConfig` accepts the new arguments, and the rule picks fp16 for 7.5 and bf16 for 8.0 and above. The real T4 run is Pending.

**What I learned.** Ask the hardware what it can do. A "supported" flag in a library can mean "works by emulation".

---

## Session 12: bfloat16 parameters left in an fp16 run

**What happened.** After the precision fix (session 11), the T4 run printed "Precision: fp16" and the backward pass worked. Then `trainer.train()` failed in gradient clipping with `"_amp_foreach_non_finite_check_and_unscale_cuda" not implemented for 'BFloat16'` ([E18](errors-and-fixes.md#e18)).

**How I found the cause.** The error names the gradient scaler of fp16 mixed precision and the type BFloat16. So some trainable parameters still had the bfloat16 type. I do not yet know which component created them. The model is loaded as float16, so the adapters were probably created or cast somewhere in the PEFT and TRL setup.

**What fixed it.** `train.py` now shows and fixes the dtypes.
- It prints the parameter counts by dtype after loading, and again after the PEFT model exists.
- Without bf16 support, it casts every trainable float16 or bfloat16 parameter to float32 (the usual rule for fp16 training with LoRA). The frozen base stays float16.
- It prints the counts a third time, and asserts that no trainable bfloat16 or float16 parameter is left.
- It also checks the base model and `model_init_kwargs` for bfloat16.

**What I checked.** On a tiny CPU model with bfloat16 adapters, the cast turned all trainable parameters into float32 and the assertions passed. The real T4 run is Pending. Its printed counts will show where the bfloat16 came from.

**What I learned.** Print the dtype of the parameters before a long run. A precision flag does not guarantee the parameters have that precision.

---

## Session 13: A plan for a free Colab T4 with limited time

**Goal.** Make the main run fit a free T4: a smaller model, a smaller dataset, and a way to survive a disconnect.

**What I did.**
- `configs/qlora_05b.yaml`: `Qwen/Qwen2.5-0.5B-Instruct`, about 4,000 severity examples (up to 1,000 per class; LOW has 1,343), about 2,000 ATT&CK examples, 2 epochs, max length 512, LoRA r=16 and alpha=32, learning rate 2e-4. Precision follows the GPU (fp16 on a T4).
- `train.py` got `--max_steps` (a test run in its own `<output_dir>_testN` folder, never pushed to the Hub), `--output_dir` (for a Google Drive path) and `--resume` (continue from the newest checkpoint). Checkpoints are saved every 100 steps.
- `train.py` now prints how many examples are longer than max length, the planned number of steps, and, after 10 steps, an estimate of the total time.

**What I checked on my laptop (no GPU).** The data selection gives 4,000 severity examples (1,000 per class) and 2,000 ATT&CK examples, 6,000 in total, which is 375 steps per epoch and 750 steps for 2 epochs. With the Qwen tokenizer, 50 of the 6,000 examples (0.8%) are longer than 512 tokens. The time estimate and the resume step count were tried with fake timings only. The real time per step is Pending until the 10-step test on Colab.

**What I learned.** A truncated example loses the end, which is the answer, so I want to know how many there are before I train. A test run must not share a folder with the real run.

---

## Session 14: A correct time estimate, and two baselines

**What I changed.**
- **Time estimate ([E19](errors-and-fixes.md#e19)).** The estimate showed 6 steps for a 20-step run, because it ignored `max_steps`. It now reads the run's real total from the trainer. A `--max_steps` test of an epoch-based config also prints the full run's time. Durations print as seconds, minutes or hours and minutes.
- **`evaluate.py`.** If more than half of a task's outputs cannot be parsed, it prints 3 raw outputs, so I can see why. It also adds a majority-class baseline to the severity results: always predict the most frequent label of the train set.
- **`src/baseline_tfidf.py`.** A TF-IDF and logistic regression classifier on `severity_train.jsonl`, evaluated on the natural and the balanced test file with accuracy, macro-F1 and the NVD/CNA breakdown. It runs on the laptop CPU. I added `scikit-learn` to `requirements-data.txt`.

**What I noticed.** The train file is class-balanced on purpose (2,000 each of CRITICAL, HIGH and MEDIUM, 1,343 LOW), so three labels tie for "most frequent". The majority baseline picks one of them by name (CRITICAL) and records the tie. It says little about the natural test distribution. The TF-IDF baseline is the more useful comparison.

**What I checked.** The code compiles. The time estimate and the baseline functions were tried with fake timings and small samples. A test run of the TF-IDF script on the current test files worked, but those files have no `meta` field yet, so the NVD and CNA parts were empty. I did not save that result. I will run `python src\baseline_tfidf.py` after rebuilding the severity files.

**What I learned.** A baseline that costs seconds on a laptop belongs in the project before any GPU run.

---

## Session 15: Preparing the main Colab run (no new results)

**Goal.** Get everything ready to run the 0.5B training and the evaluation in as few Colab sessions as possible, and keep the data files safe.

**What I prepared.** No result was produced in this session. These are code and documents only.
- `notebooks/colab_main_run.ipynb` (outputs cleared): GPU check, clone or `git pull`, install, secrets, Drive, a 10-step test, full training, resume, three evaluations (zero-shot, few-shot with 4 examples, fine-tuned), baselines, saving results, summary tables.
- `docs/run-sheet.md`: the commands for the laptop and for Colab, what to paste back, how to resume.
- `src/check_dataset_unchanged.py`: line counts and SHA-256 of the 7 dataset files, with `--save` and `--compare`. It never overwrites the files.
- `clean_cves.py` now writes `stats_clean.json` itself, including the NONE step and the CVEs read per year. The hand-made file stays until the script is run again.
- `evaluate.py` runs on both severity test files in one run, has two baselines that use the natural validation file and "always MEDIUM", and stops if the adapter and the base model do not match.
- `src/baseline_majority.py` and `src/summarize_results.py`. Test runs of `train.py --max_steps` and the smoke test write their loss logs to `results/smoke/`.
- `.gitignore` now lists `cves_clean.jsonl`, `stats.json` and `data/backup/`. The command `git ls-files data/processed` shows that git never tracked `cves_clean.jsonl` or `stats.json`.

**What I checked on the laptop.** The scripts compile. Small tests with made-up inputs worked for the dataset check (same and changed files), the summary tables, the adapter check, the baselines and `clean_cves.py` stats. A run of `evaluate.py` with stand-in model functions produced the new results structure. No model was loaded.

**What is still open.** Rebuilding the cleaned file and the datasets on the laptop (and comparing the hashes), the 10-step test, the training, all model evaluations, the Hub upload and the model card values. All of these are Pending.

**What I learned.** A fingerprint check before a rebuild is cheap, and it protects every later comparison.

---

## Session 16: A re-run that ran out of memory

**Goal.** Refresh the cleaning stats, run the dataset builders once more and compare the files with a saved fingerprint, before the main Colab run.

**What happened.** I saved the fingerprints of the 7 dataset files and ran `clean_cves.py`. It worked and rewrote `cves_clean.jsonl` and `stats_clean.json`. Then `build_cve_dataset.py` stopped with a `MemoryError` in the near-duplicate step ([E20](errors-and-fixes.md#e20)). That step keeps a MinHash index for about 131,000 records and needs several GB of free RAM. Other programs were using most of the 5.85 GB of this laptop.

**How I found the cause.** The traceback ended inside `datasketch` while inserting into the index, and the exact dedup step before it had finished. The free memory was about 0.6 GB.

**What I decided.** I did not retry and I did not change `num_perm`, because that would change the result. The check script showed that all 7 dataset files were unchanged, so the earlier build is still valid. The first successful build ran earlier on this laptop. This re-run was skipped, not fixed. Running it once more when memory is free is only an optional reproducibility check.

**A second memory problem.** Later, `baseline_majority.py` and `make_figures.py` failed at start-up with an OpenBLAS memory error ([E21](errors-and-fixes.md#e21)). Setting `OPENBLAS_NUM_THREADS=1` fixed it without any code change.

**What I learned.** Saving fingerprints before a rebuild paid off at once: a failed rebuild is harmless when I can prove the files did not change. I also learned to close other programs before the memory-heavy steps. I have not written any new numbers into the docs in this session.

---

## Session 17: Planning the advanced experiments and a traceable results table

**Goal.** Make the project more than one fine-tuning run, and make every number I might quote traceable to a file. No training and no model evaluation ran in this session.

**What I wrote.**
- `docs/roadmap-advanced.md`: for each experiment a hypothesis, the command, the metric, the cost ("unknown until measured"), an acceptance check and the sentence I may claim after a real run. Tier 1 is checks of the finished model, Tier 2 is three ablations, Tier 3 is a recommendation to skip preference tuning because the task has one correct label per example.
- `docs/evaluation-protocol.md`: the exact test files, decoding settings, parsing rules, metrics and the fairness rule (same seed, output length, batch size and 4-bit setting for every compared run).
- Scripts: `significance.py` (bootstrap intervals and a paired test), `make_error_sample.py`, `calibration.py`, `merge_and_check.py`, `compare_precision.py`, `eval_forgetting.py`, `make_label_source_sets.py`, `collect_results.py`, and a new `run_ablations.py` with seven configs in `configs/ablations/`. `evaluate.py` now saves the CVE id of each example and, with `--save-label-probs`, the label probabilities.
- `notebooks/colab_experiments.ipynb` (outputs cleared) and a new section in `docs/run-sheet.md`. `colab_main_run.ipynb` is unchanged.
- A rewritten README with a status table, results tables with Pending cells, limitations, reproduction steps, a repository tree and license notes. The model card now has out-of-scope use and a bias and label-noise section.
- `docs/experiment-log.md` and `docs/results-ledger.md` (written by `collect_results.py`). When I generated it, 23 of 62 facts were Done: the data counts and the baselines. Every model fact was Planned.

**What I checked.** The scripts compile. I tried the parts that need no GPU with made-up inputs: the paired test (the exact test gave the value I computed by hand), the calibration error, the error sample, the label-source sets, the ablation table and the facts table. The scripts that load a model (`merge_and_check.py`, `compare_precision.py`, `eval_forgetting.py`, the label probabilities in `evaluate.py`) have not run, so they may still need fixes on Colab.

**The label-source sets.** `make_label_source_sets.py` built two sets of 1,600 examples (400 per class) from the train file, with CNA shares of exactly 16.0% and 50.0%. The train file has 1,173 CNA examples in total (210 CRITICAL, 310 HIGH, 308 MEDIUM, 345 LOW), so 200 per class is the most that is possible at 50%. This is a small experiment and it does not explain why the label source shifts.

**Licenses.** I read the front matter of the official model card of `Qwen/Qwen2.5-0.5B-Instruct`: Apache-2.0. The ARC dataset card says CC BY-SA 4.0. The NVD notice text comes from its terms of use. The MITRE license text I could only read in copies on other sites, because the official page did not load, so I marked it "to be verified". My own license is Pending.

**Correction to an earlier entry.** In session 12 I wrote that I did not know which component made the adapters bfloat16. The smoke-test log shows it: 8,798,208 trainable parameters, the LoRA adapters, were bfloat16 after the PEFT model was created, while the base model was float16. The log does not show which component chose bfloat16. After the float32 cast the same 8,798,208 parameters were float32 and the 20 steps ran. I updated E18.

**What I learned.** Writing the hypothesis, the acceptance check and the allowed claim before an experiment keeps me from fitting the story to the numbers afterwards. A facts table that is generated from files cannot drift from the files.

---

## Session 18: The main run on Colab, and what it showed

**Goal.** Train the 0.5B model on the Colab T4, evaluate it with the same settings as the base model and the baselines, and write down what happened without improving the story.

**What happened.**
- The Colab setup worked ([E22](errors-and-fixes.md#e22)): Python 3.13, newer packages than the laptop, a Tesla T4. The 10-step test estimated about 31 min for the full run. The full run took 1746 s (744 steps, mean training loss 0.5353). The loss fell from 2.613 at the first logged step to 0.4157 at the last.
- Then I ran the resume cell on the finished run. It did nothing useful, but it rewrote `results/train_qlora_05b.json` with a run time of 0.0047 s and a loss of 0 ([E23](errors-and-fixes.md#e23)).
- I ran the three evaluations (zero-shot, few-shot, fine-tuned) and the two baselines, downloaded `results_download.zip` and unzipped it into the project. The two baseline files in the zip are the same as the ones from the laptop (the same content, only the line endings differ).

**How I found the overwritten file.** The text log has two training blocks. The first ends with `train_runtime 1746` and `train_loss 0.5353`. The second starts with `Resuming from .../checkpoint-744` and ends with `train_runtime 0.0047`. The json held the second block's values. Its `log_history` was intact: I compared the 744 loss entries with the text log and all 744 agree.

**What I did about it.** I did not edit the old json. I wrote the real values (from the text log) to a new file, `results/train_qlora_05b_summary.json`, with `"source": "text log"`. `collect_results.py` and the docs read that file. I changed `train.py` so that `--resume` on a finished run prints that the run is complete and changes nothing. I tested it with stand-in libraries on the laptop. It has not run on Colab. The run sheet now says not to run the resume cell after a finished run.

**What the results say.**
- On severity the fine-tuned model is clearly better than the zero-shot and the few-shot base model, but **below the TF-IDF baseline on both test files**: macro-F1 0.400 against 0.448 on the natural file and 0.485 against 0.549 on the balanced file ([E24](errors-and-fixes.md#e24)). It is one run with one seed and I have not run a significance test, so I do not know if the gap is larger than noise. I will not write that the fine-tuned model beats TF-IDF.
- On ATT&CK the fine-tuned model has exact match 0.421 and parent match 0.572. The base model has 0.000 for both. 45 of the 1,642 ids it predicted are not in the project's data.
- All three models gave a severity for 50 of 50 made-up CVE ids.
- The gap between NVD-labelled and CNA-labelled examples is smaller for the fine-tuned model than for TF-IDF (0.051 against 0.096 in macro-F1 on the natural file). One run, one seed.
- On the natural test file the fine-tuned model answered LOW 181 times for 26 true LOW examples (17 right). On the balanced file it answered LOW 150 times for 150 true LOW examples. A possible reason for the many LOW answers is the class-balanced training set (25% LOW); I did not test it.

**What I do not know.** The run had 744 steps while my plan said 750. The log shows epoch 1.0 at step 372, so an epoch had 372 steps instead of 375. I do not know why, and I wrote "cause unconfirmed". I also did not look into the three steps (1, 3 and 16) where the gradient norm is `nan`.

**A second problem.** The predictions files of the main evaluation have no CVE ids ([E25](errors-and-fixes.md#e25)), because the code that made them did not save them yet. The paired test, the error sample and calibration need them. The evaluation has to be run again for the fine-tuned model (cell 1.2 of the experiments notebook), and optionally for the base models. The run sheet explains the trade-off.

**What I changed in the repository.** `requirements-train.txt` is pinned to the Colab versions I recorded. `make_figures.py` now draws a training loss chart and two evaluation charts. `collect_results.py` reads the summary file, and now has 62 of 81 facts Done (see `docs/results-ledger.md`). The README, the metrics ledger, the experiment log, the stage 06 and 07 pages and the model card hold the real numbers.

**What I learned.** A simple baseline can beat a fine-tuned model, so the baseline has to be in the project from the start. A resume option needs a guard. And I should save the id of every example with its answer in the first run.

---

## Session 19: A learning-focused documentation pass

**Goal.** Keep the plan, the stages and the experiments as they are, but make the docs explain *why* each step of fine-tuning works, and remove wording that was about using the numbers outside the project.

**What I changed.**
- The table of every number with its source file is now `docs/results-ledger.md` (written by `src/collect_results.py`). The roadmap rows now say what each experiment teaches and what its result would show. The empty Q&A page became `docs/study-questions.md`, with 21 concept questions answered from this project. Training resume (`--resume`, the resume cell, E23) is unchanged.
- Every stage page has a "Why this works" section: the idea, a worked example with numbers from this repo, and common mistakes. The evaluation and results pages also have "What the results mean", read only from `results/*.json` and the predictions files.
- The glossary has 28 new terms. `docs/overview.md` shows the whole flow in one diagram. `docs/completion-checklist.md` lists what is left, each item with an acceptance check.

**What I found while writing the examples.**
- The LoRA count adds up exactly. Rank 16 on 7 layers of each of 24 layers, with the model's sizes, gives 366,592 parameters per layer and 8,798,208 in total, the number in the training log. That is 1.78% of the 494,032,768 base parameters (computed from the log, counting two 4-bit weights per byte).
- The three `nan` gradient steps (1, 3 and 16) are each followed by a step with the same learning rate. That fits skipped optimizer steps under fp16 loss scaling, and it also explains why the learning rate peaked at step 34 and not at step 30. I have not confirmed it in the code.
- On the natural test file, 458 of the 549 wrong severity answers that had a label are one level away from the gold label. The largest kinds are MEDIUM answered as HIGH (163) and MEDIUM answered as LOW (115).
- On ATT&CK, 248 of the 950 wrong answers name the right parent technique. The few-shot base model answered the same id, `T1249.001`, 1,266 times. That id is not in the data.

**What I learned.** Doing the arithmetic myself (the LoRA parameter count, the macro-F1 of "always MEDIUM", the learning rate per warmup step) and finding that it matches the logs is the clearest check that I understand what the code does.

---

## Session 20: Tier 1 results and the first ablation

**Goal.** Run the checks of the finished model (Tier 1) and the reference ablation on Colab, then write down only what the result files show.

**What happened.**
- I re-ran the fine-tuned model on both severity files with CVE ids and label probabilities, and the two base models with ids. All three reproduce the main scores exactly, so the paired checks compare the same answers as the main evaluation.
- The log shows a CUDA out-of-memory warning during the probability pass (4.8 GB asked, 1.8 GB free), but the run finished and every readable answer has probabilities ([E26](errors-and-fixes.md#e26)).
- Colab ran an older commit and wrote `docs/resume-facts.md` there ([E28](errors-and-fixes.md#e28)). I did not copy it back.

**What the checks say.**
- **Paired test against TF-IDF.** The fine-tuned model is lower on macro-F1 in all six groups. The 95% bootstrap interval is below 0 for all labels and NVD labels on both files (natural all: -0.047, from -0.076 to -0.018), and includes 0 for CNA labels. McNemar's test is about accuracy, not macro-F1, so it can disagree: on the natural CNA group it gives p = 0.016 while the macro-F1 interval includes 0.
- **Calibration.** The model is overconfident: ECE 0.141 on the natural file and 0.119 on the balanced file. Every bin with more than 3 answers has accuracy below its confidence. The top bin of the balanced file has 47 answers with accuracy 0.766, so single bins are noisy.
- **Confusion matrices.** On the balanced file, 228 of the 309 wrong answers that have a label are one level off (I counted this from the predictions file; it matches the count read from the chart). 43 of the 150 LOW examples are answered as HIGH or CRITICAL. On the natural file MEDIUM is 51% of the examples, but the model answered MEDIUM only 253 times for 510. A possible reason is the class-balanced training set; I did not test it.
- **Merge check.** 196 of 200 answers are identical after merging. Accuracy 0.455 with the adapter and 0.435 merged. The 1.75% trainable share in this file and the 1.78% in my earlier calculation use different denominators (base + adapter, against base alone) ([E27](errors-and-fixes.md#e27)).
- **4-bit against fp16.** Macro-F1 0.396 and 0.393 on 300 examples, peak GPU memory 1,874 MB and 2,404 MB.
- **Forgetting.** ARC-Easy 0.640 (base) and 0.637 (fine-tuned), McNemar p = 1.0. No clear change.
- **Ablation reference run** `abl_r16_n4000`: 1 epoch, 372 steps in 857 s, severity macro-F1 0.383 natural and 0.466 balanced, ATT&CK exact 0.176. The main run has 2 epochs, so I keep it out of the ablation table except as a labelled reference.

**The 744 steps.** I recounted the 6,000 training examples on the laptop with the cached tokenizer and the chat template written by hand, using the same seed and selection as `train.py`. The recount reproduces the logged length check (50 examples longer than 512 tokens, median 93, longest 2,677). In all 50 the prompt alone is already 512 tokens or more, so the whole answer is cut. If TRL's "Dropping fully masked examples" step removes them, 5,950 examples are left, which is 1,488 batches of 4, which is 372 steps per epoch and 744 for 2 epochs, exactly the logged number. The ablation also had 372 steps. The log does not print how many examples were dropped, so I wrote "likely cause, not confirmed".

**The adapter folder.** The merge check reports 244.0 MB for the folder, but the adapter weights alone should be about 35 MB. The script adds up every file in the folder, subfolders included. I have not seen what the folder holds. I changed `upload_to_hub.py` to send only `adapter_config.json` and `adapter_model.safetensors`.

**What I learned.** A paired test changes the story from "lower" to "clearly lower for most groups, not for CNA labels". And two tests can disagree because they measure different things (macro-F1 and accuracy).

## Session 21: Draft error labels, a read-only check, and the next Tier 2 runs

**What I did.**
- **Error analysis.** I gave each of the 30 sampled mistakes a draft category and a short note, in a new file `results/error_analysis_finetuned_05b_severity_test_draft.csv`. My own CSV stays as it was. The draft counts are adjacent 11, text_too_vague 8, far 4, other 4, cna_style 3. These are draft labels and I still have to review every row. Something I noticed while labelling: the 4 "other" rows all have VulDB wording in the text, like "classified as critical" or "declared as problematic", and the model's answer seems to follow that word. This is a draft observation; I have not tested it.
- **A read-only check.** `src/diagnose_run.py` counts the training examples before and after TRL drops the fully masked ones, and lists the files in the adapter folder with their sizes. It trains nothing. It is cell 1.11 of `notebooks/colab_experiments.ipynb`. Until I paste its output, the 744 steps keep the label "likely cause, not confirmed".
- **Next Tier 2 runs.** One notebook cell per run, in this order: `abl_r8_n4000`, `abl_r32_n4000`, `abl_cna16`, `abl_cna50`, `abl_r16_n2000`, `abl_r16_n1000`. The time estimates come from the one measured run (856.9 s training, about 22 min for the whole cell), scaled by the planned steps. The other runs may differ.
- **Optional run, not in the plan.** A training set with the natural test file's class mix, to test whether balanced training explains the low number of MEDIUM answers. MEDIUM can only reach 50.0% (2,000 of 4,000), because the training file has 2,000 MEDIUM examples. I prepared it but did not add it to the plan.

**What I learned.** Labelling mistakes by hand shows patterns that the numbers do not show, like the VulDB wording. A draft label is still a guess until I check it.

## Session 22: The Tier 2 ablation results

**What I did.**
- **Import.** I copied only the new `abl_*` result files, their predictions and charts, and the new `ablations.md` and `ablations.png` into `results/`. Logs stay out of git. `baseline_majority.json`, `baseline_tfidf.json`, `baseline_tfidf_predictions.jsonl`, `train_qlora_05b_summary.json` and the draft error CSV differ from the zip only in line endings. `precision_compare.json` differs in two timing values. I kept my copies of all of them, and the error-analysis CSV files were not touched.
- **Check.** Every number in `results/ablations.md` equals the value in its `abl_*.json`, and the results ledger (built by a script) gives the same values. No mismatch.
- **All 7 planned runs have results.** Natural macro-F1: rank 8, 16, 32 give 0.381, 0.383, 0.375. Size 1,000, 2,000, 4,000 give 0.285, 0.381, 0.383. The label-source runs give 0.334 (16% CNA) and 0.303 (50% CNA), with 1,600 severity examples, so they are compared with each other only. ATT&CK exact match is 0.066, 0.176 and 0.270 for rank 8, 16 and 32, one seed each.
- **Optional natural-mix run.** Natural macro-F1 0.421 and balanced 0.362, against 0.383 and 0.466 for `abl_r16_n4000`, which has the same settings with class-balanced training. The model answered MEDIUM 615 times for 510 true MEDIUM examples (247 for the balanced-training run) and never answered LOW correctly. It fits the idea that the training class mix matters, but it is one seed and I did not test other causes. ECE was not computed for this run.

**What I could not check.** The six new `train_abl_*.json` files are not imported, so training time, loss and steps of those runs stay Pending. The output of `src/diagnose_run.py` is not in the logs, so the 744 steps keep the label "likely cause, not confirmed".

**What I learned.** One seed is thin evidence. I wrote the numbers and the possible reasons, and I did not call anything a trend.

## Session 23: Training summaries, a post-hoc script and a seed check

**What I did.**
- **Training summaries.** I copied the training results of the new ablation runs as small summary files (`results/ablations/train_abl_*.json`: settings, training time, mean loss and optimizer steps; the loss of every step and the Colab folder path are left out). The six planned cells and the optional run are now Done in the ledger. Steps: 372 (rank 8, 16, 32), 248 (2,000 examples), 187 (1,000), 225 (both label-source runs) and 371 for the natural-mix run. Training times run from 426 s to 881 s. Possible reason, not tested, for 372 of 375, 248 of 250 and 371 of 375: dropped examples, as for the 744 steps.
- **Seed.** Every run used seed 42: the training seed is the `seed` field of the YAML config (it is saved in each training file), and the evaluation seed is 42 in each result file. `train.py` and `run_ablations.py` have no `--seed` option. The seed also decides which examples are picked per class.
- **Post-hoc script.** `src/posthoc_correction.py` fits a temperature and one weight per class on validation probabilities and applies them unchanged to the test files. I checked on the laptop that its "before" numbers reproduce the main results from `results/finetuned_05b_probs_predictions.jsonl` (accuracy 0.448 and 0.483, macro-F1 0.400 and 0.485, ECE 0.141 and 0.119) and that the validation ids do not overlap with the test ids. The self test on made-up numbers passed. I did not run it on real data: the validation probabilities do not exist yet.
- **Seed check.** Two configs and one notebook cell (2.4c) for `abl_r16_n1000` with seeds 43 and 44. Not run.

**What is still open.** The validation probabilities (one Colab command, in stage 10), the post-hoc run, and the two seed runs. The 744 steps stay "likely cause, not confirmed" until the output of `src/diagnose_run.py` is available.

**What I learned.** A correction fitted on the natural validation mix can only be judged against the natural test file; on the balanced file it may hurt, so both are reported.

## Session 24: Seed check, the dropped examples, pictures

**What I did.**
- **Seed check.** I imported the two extra seeds of `abl_r16_n1000` (seed 43 and 44) and made small summaries of their training files. Natural macro-F1 is 0.285, 0.245 and 0.334 for seeds 42, 43 and 44, balanced 0.362, 0.362 and 0.379, ATT&CK exact 0.113, 0.133 and 0.108. I checked each value against the result files. The natural spread is 0.089, so the rank differences of the table (0.375 to 0.383) are inside it. This is one config and three seeds, so I did not apply it to other runs.
- **`run.seed` and the training seed.** In the result file `run.seed` is the evaluation seed (42). The training seed is `config.seed` in the training file.
- **The 744 steps.** Cell 1.11 shows that TRL dropped 50 of 6,000 examples (5,950 left, 372 steps per epoch). The author's own check found 0 prompts longer than 512 tokens, so my earlier explanation (the prompt fills the 512 tokens in all 50 long examples) is not supported. My laptop recount said the opposite, and I did not try to reconcile the two, since my recount used a chat template written by hand. Count confirmed, cause not confirmed. The raw output of cell 1.11 is not in the repo.
- **The 244 MB folder.** Cell 1.11 ran on a placeholder folder with only `adapter_config.json`, so it says nothing about the 244 MB. Still open.
- **Natural-mix time.** The log of the second run says 847.2 s and my summary says 862 s. They come from two different runs of the same config and seed: the first run (11 Dec, 861.9 s, files in `results/`) and a second run (12 Dec, 847.2 s, not imported). Nothing was wrong in the docs; I added the note. The second run's scores differ a little (natural macro-F1 0.422 against 0.421).
- **Pictures.** I copied six result charts to `docs/images/` (all under 100 KB) and embedded them in the README and in stages 07, 08, 09 and 10, each with a sentence and the real value.

**What is still open.** The validation probabilities are not saved (the adapter was missing in Colab), so the post-hoc correction stays Pending. `docs/images/project_flow.svg` is not in the repo yet.

**What I learned.** Same config, same seed, different run: the numbers move a little. And with three seeds a gap of 0.008 means nothing.

## Session 25: Colab adapter check, status and blockers, size list

**What I did.**
- **Project flow picture.** `docs/images/project_flow.svg` (760 by 480, plain SVG, valid XML, 8.8 KB) is embedded in the README and in `docs/overview.md`.
- **Adapter check in the notebooks.** Cell 0.4 of `notebooks/colab_experiments.ipynb` used to check only that `adapter_config.json` exists. It now stops unless both `adapter_config.json` and a non-empty `adapter_model.safetensors` are in the folder, and prints their sizes. The main notebook has the same check before cell 9c. A new optional cell uploads the two files (0.4b in the experiments notebook, 9b2 in the main notebook). No cell creates an adapter or a config. I did not run any of this on Colab.
- **Error entry.** [E29](errors-and-fixes.md#e29) records that a placeholder config hid a missing adapter. It states only what you reported: cells 1.2, 1.6, 1.7 and 1.8 failed, and cell 1.11 printed the size of the placeholder folder. The exact error texts are not in the repository.
- **Cell numbers.** I compared every "cell X.Y" reference in the docs and notebooks with the notebook headings. One was wrong (cell 0.3 said "cells 0.2 and 0.5", now "0.2 and 0.4"). The notebooks are valid JSON and have no outputs.
- **Status.** The completion checklist has a new table of open items, each with its blocker, your action and the file that must exist before it is Done. The README has a short version.
- **Hub dry run.** The adapter folder does not exist on the laptop, so the dry run could not list real adapter files. Run against a stand-in folder, it uploads nothing except the model card and reports the two adapter files as missing. The code uploads only the two files of its allow-list and the card, so no checkpoint or optimizer file can go.

**What is still open.** Everything in the blockers table. Nothing was marked Done without its file.

**What I learned.** Check for the file that matters (the weights), not for a small config. A placeholder makes the failure appear later and in other cells.

**Colab with a full Drive (session 25, later).** In `notebooks/colab_experiments.ipynb`, Drive is now used only to read the adapter. Cell 0.4 uses `/content/drive/MyDrive/cyber-slm/qlora_05b` when both adapter files are there, and otherwise `/content/qlora_05b` (cell 0.4b). Logs, ablation adapters and results stay in `/content`; the copies to Drive in cells 1.10 and 2.5 are removed and only the zip download is kept. New cell 1.9b computes probabilities on the validation file (never a test file) and downloads `val_probs.zip`. The notebook says not to use Run all, and `docs/run-sheet.md` lists the cells that are already done. Cost: a disconnect now loses unfinished training runs, because their checkpoints are no longer on Drive. Not run on Colab.
