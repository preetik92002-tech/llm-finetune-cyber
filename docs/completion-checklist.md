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

## Remaining

| # | Item | Acceptance check | Status |
|---|---|---|---|
| 1 | Answers with CVE ids | `results/finetuned_05b_probs_predictions.jsonl` exists, every severity line has an `id`, and its accuracy and macro-F1 equal the main evaluation (0.448 / 0.400 natural, 0.483 / 0.485 balanced) or the difference is explained | Done (1,600 of 1,600 lines have an id; the scores are identical) |
| 2 | Tier 1 results | Each Tier 1 item of the [roadmap](roadmap-advanced.md) has its result file, its acceptance check in the roadmap passes, and its row in the [experiment log](experiment-log.md) is filled | In progress: all result files exist; the 30 sampled mistakes have draft categories that the author still has to review; the merge check meets its proposed threshold exactly (196 of 200 = 98.0%) |
| 3 | Tier 2 results | `results/abl_*.json` exist for the planned runs (or a run is marked "not run, reason") and `results/ablations.md` is built from them | Done: result files and training summaries exist for 7 of 7 runs, and `results/ablations.md` is built from them. Optional and still Pending: the seed check and the post-hoc correction |
| 4 | Final tables | The README, `docs/metrics.md` and the model card show no Pending cell for an experiment that has a result file. `python src/collect_results.py --write docs/results-ledger.md` shows every reported number as Done | Pending |
| 5 | Model card without TODO | `MODEL_CARD.md` contains no `TODO`. `python src/upload_to_hub.py --repo-id <name>` passes its TODO check (it stops while a TODO is left) | Pending |
| 6 | License decision | The author has chosen a license, a `LICENSE` file is added, and the README and model card name it | Pending |
| 7 | Fresh-clone reproducibility check | In a new folder: clone, `pip install -r requirements-data.txt`, run the data stages, then `python src/check_dataset_unchanged.py` prints the same line counts and SHA-256 hashes for the 7 dataset files as the committed files have; `python src/baseline_tfidf.py` gives the same scores as `results/baseline_tfidf.json` | Pending |
| 8 | Open questions written down | The cause of 744 instead of 750 steps is either found and documented or stays "unconfirmed" with what was checked | In progress: the dropped count is confirmed (50 of 6,000, cell 1.11) and the cause stays unconfirmed; the adapter folder size (244.0 MB) is not explained (cell 1.11 ran on a placeholder folder with only `adapter_config.json`) |
| 9 | Final link and hygiene check | All relative links and anchors resolve; every stage page has the template headings; no notebook has outputs; a scan finds no token, key or local path; no file over 10 MB is tracked | Pending (run it as the last step) |
| 10 | Hub upload | `python src/upload_to_hub.py` uploads the adapter and the card to a private repository chosen by the author | Optional |
