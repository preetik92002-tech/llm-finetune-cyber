# Completion checklist

What is left before the project can be called complete. Each item has an acceptance check: a test that anyone can repeat to see whether it is done. Status is **Done**, **Pending** or **Optional**.

Home: [README](../README.md) | Docs index: [README](README.md) | Roadmap: [roadmap-advanced.md](roadmap-advanced.md) | Results ledger: [results-ledger.md](results-ledger.md)

> Update rule: change a status only when its acceptance check passes, and add a journal entry.

## Already done

| Item | Acceptance check | Status |
|---|---|---|
| Data pipeline (stages 02 to 04) | `python src/check_dataset_unchanged.py --compare` prints SAME for all 7 dataset files | Done |
| Baselines | `results/baseline_majority.json` and `results/baseline_tfidf.json` exist and are listed as Done in the ledger | Done |
| Main training run | `results/train_qlora_05b_summary.json` exists (744 steps, 1746 s, mean loss 0.5353) | Done |
| Main evaluation | `results/zeroshot_05b.json`, `fewshot_05b.json`, `finetuned_05b.json` exist with both severity test files and the ATT&CK test file | Done |
| Resume guard | `train.py --resume` on a finished run prints that the run is complete and leaves the result file unchanged | Done on the laptop with stand-in libraries. The Colab check is Pending |

## Open items and what blocks each one

Nothing here is marked Done. An item becomes Done only when the file named in the last column exists and the acceptance check passes.

| Open item | What blocks it | Your action | File that must exist before it is Done |
|---|---|---|---|
| Validation probabilities | The adapter files are not in Colab. A placeholder config hid this ([E29](errors-and-fixes.md#e29)) | 1. Download `adapter_config.json` and `adapter_model.safetensors` from the old Drive folder. 2. In Colab, upload them with cell 0.4b of `notebooks/colab_experiments.ipynb`. 3. Run the validation-probability command from [stage 10](stage-10-extensions/README.md#post-hoc-correction-pending-not-run-yet) | `results/finetuned_05b_val_probs_predictions.jsonl` |
| Post-hoc correction run | Needs the validation probabilities above | After they exist, run `python src/posthoc_correction.py` | `results/posthoc_correction.json` |
| Review of the 30 draft error labels | Needs your review | Go through `results/error_analysis_finetuned_05b_severity_test_draft.csv` row by row and fill your own `results/error_analysis_finetuned_05b_severity_test.csv`. Then tell me, and I update the counts | Your reviewed `results/error_analysis_finetuned_05b_severity_test.csv`. The ledger row stays Draft until then |
| The 244 MB adapter folder | The only listing so far came from a placeholder folder with one file. The real Drive folder was never listed | List the real folder on Drive (names and sizes), or run cell 1.11 where that folder is mounted, and paste the output | The pasted listing (or its log in the next results zip) |
| The cause of the 50 dropped examples | Not known. The prompt-length explanation is not supported ([metrics](metrics.md)) | None yet | Not applicable until a new test is designed |
| Hub repository name and license | Your decision | Choose the repository name and the license | `LICENSE` file, and the name and license in `README.md` and `MODEL_CARD.md` |
| Adapter on the Hub | Needs the two adapter files, the repository name and the license | After the decisions above, run `python src/upload_to_hub.py --repo-id <name>` (a dry run is available) | The model page on the Hub, and a recorded upload log |
| Model card without TODO | Needs the license, the repository name and the reviewed error labels | Fill the remaining fields | `MODEL_CARD.md` with no `TODO` |
| Article | Not written | Write it | An article file in the repository, or the link you choose to record |
| Posts | Not written | Write them | The text or links you choose to record |
| Fresh-clone reproducibility check | Not run | Run the check in item 7 below in a new folder | The printed line counts and hashes, pasted into the journal |

## Remaining

| # | Item | Acceptance check | Status |
|---|---|---|---|
| 1 | Answers with CVE ids | `results/finetuned_05b_probs_predictions.jsonl` exists, every severity line has an `id`, and its accuracy and macro-F1 equal the main evaluation (0.448 / 0.400 natural, 0.483 / 0.485 balanced) or the difference is explained | Done (1,600 of 1,600 lines have an id; the scores are identical) |
| 2 | Tier 1 results | Each Tier 1 item of the [roadmap](roadmap-advanced.md) has its result file, its acceptance check in the roadmap passes, and its row in the [experiment log](experiment-log.md) is filled | In progress: all result files exist; the 30 sampled mistakes have draft categories that the author still has to review; the merge check meets its proposed threshold exactly (196 of 200 = 98.0%) |
| 3 | Tier 2 results | `results/abl_*.json` exist for the planned runs (or a run is marked "not run, reason") and `results/ablations.md` is built from them | Done: result files and training summaries exist for 7 of 7 runs, and `results/ablations.md` is built from them. The optional seed check is Done (`results/abl_r16_n1000_seed43.json`, `..._seed44.json`). The optional post-hoc correction is Pending: it needs the validation probabilities |
| 4 | Final tables | The README, `docs/metrics.md` and the model card show no Pending cell for an experiment that has a result file. `python src/collect_results.py --write docs/results-ledger.md` shows every reported number as Done | Pending |
| 5 | Model card without TODO | `MODEL_CARD.md` contains no `TODO`. `python src/upload_to_hub.py --repo-id <name>` passes its TODO check (it stops while a TODO is left) | Pending |
| 6 | License decision | The author has chosen a license, a `LICENSE` file is added, and the README and model card name it | Pending |
| 7 | Fresh-clone reproducibility check | In a new folder: clone, `pip install -r requirements-data.txt`, run the data stages, then `python src/check_dataset_unchanged.py` prints the same line counts and SHA-256 hashes for the 7 dataset files as the committed files have; `python src/baseline_tfidf.py` gives the same scores as `results/baseline_tfidf.json` | Pending |
| 8 | Open questions written down | The cause of 744 instead of 750 steps is either found and documented or stays "unconfirmed" with what was checked | In progress: the dropped count is confirmed (50 of 6,000, cell 1.11) and the cause stays unconfirmed; the adapter folder size (244.0 MB) is not explained (cell 1.11 ran on a placeholder folder with only `adapter_config.json`) |
| 9 | Final link and hygiene check | All relative links and anchors resolve; every stage page has the template headings; no notebook has outputs; a scan finds no token, key or local path; no file over 10 MB is tracked | Pending (run it as the last step) |
| 10 | Hub upload | `python src/upload_to_hub.py` uploads the adapter and the card to a private repository chosen by the author | Optional |
