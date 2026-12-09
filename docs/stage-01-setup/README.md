# Stage 01: Setup

**Status:** Done

## Goal

This stage sets up the folders, a Python environment and the packages, so every later stage runs with one command.
It also sets the rule to keep secrets out of the code.

## Concepts

- A [virtual environment](../glossary.md#virtual-environment) is a private box of Python packages for one project.
- There are two requirements files because there are two places to run. `requirements-data.txt` is for the laptop (data stages 02 to 04). `requirements-train.txt` is for Google Colab (training and evaluation). It has no `torch`, because Colab already has it. Versions are not pinned yet.
- An [API key](../glossary.md#api-key) is optional. With an NVD key the download is much faster, because the [rate limit](../glossary.md#rate-limit) is higher. The key lives in a `.env` file ([environment variable](../glossary.md#environment-variable-env)). `.env` is in `.gitignore`.
- Secrets never go into code, docs, screenshots or the terminal output. On Colab, tokens come from Colab Secrets. If a secret is ever exposed, it must be revoked ([E13](../errors-and-fixes.md#e13)).

## Flowchart

```mermaid
flowchart LR
    A["Open the project folder"] --> B["Create a virtual environment"]
    B --> C["pip install -r requirements-data.txt"]
    C --> D{"Have an NVD API key?"}
    D -- yes --> E["Put it in .env"]
    D -- no --> F["Continue without a key (slower)"]
    E --> G["Ready for stage 02"]
    F --> G
```

## What the code does

No Python code runs in this stage. These files set the project up:

| File | Job |
|---|---|
| [requirements-data.txt](../../requirements-data.txt) | Laptop packages: `requests`, `python-dotenv`, `datasketch`, `pyyaml`, `scikit-learn` (for the TF-IDF baseline) |
| [requirements-train.txt](../../requirements-train.txt) | Colab packages, pinned to the versions of the main run (except wandb, matplotlib and pyyaml, which were not recorded): `transformers`, `trl`, `peft`, `bitsandbytes`, `datasets`, `accelerate`, `wandb`, `matplotlib`, `scikit-learn`, `pyyaml` |
| [.gitignore](../../.gitignore) | Keeps raw data, model weights, `.env` and caches out of git |
| [configs/dataset.json](../../configs/dataset.json) | Settings for the dataset builder (used in stage 04) |

| Folder | Holds |
|---|---|
| `data/raw/` | Downloads (git-ignored) |
| `data/processed/` | Clean data, datasets and stats files |
| `src/` | The scripts |
| `configs/` | Settings files |
| `notebooks/` | The Colab notebook |
| `results/` | Metrics and plots from real runs |
| `docs/` | These docs, with charts in `docs/images/` |

## How to run

Go to the project folder first (see [E01](../errors-and-fixes.md#e01)), then:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-data.txt
```

Optional, in a file named `.env` in the project root:

```
NVD_API_KEY=<your key>
```

On Colab, the notebook `notebooks/run_on_colab.ipynb` installs `requirements-train.txt` and reads the tokens from Colab Secrets.

## Results and metrics

Nothing is measured in this stage. See [metrics.md](../metrics.md) for the stages that are.

## Why this works

**The idea.** A result is only worth something if it can be made again: the same data, the same code, the same package versions and the same seed. Setup is where that is decided.

**A worked example from this repo.** The laptop and Colab did not have the same packages. The laptop's `transformers` was 4.57.6 (printed in a warning on the laptop), while the Colab run used 5.24.1. Training code that works with one version can warn or break with another: the Colab logs show `gradient_checkpointing is deprecated and will be removed in v6` ([E22](../errors-and-fixes.md#e22)). That is why `requirements-train.txt` is now pinned to the versions of the run that worked, and why every config sets `seed: 42`.

**Common mistakes.**
- Leaving versions unpinned, then not being able to repeat a run months later.
- Running commands from the wrong folder, so relative paths point nowhere ([E01](../errors-and-fixes.md#e01)).
- Writing a token into a notebook cell. Tokens belong in `.env` on the laptop and in Colab Secrets in the cloud ([E13](../errors-and-fixes.md#e13)).

## Errors faced in this stage

- [E01](../errors-and-fixes.md#e01): commands run from the wrong folder.
- [E12](../errors-and-fixes.md#e12): README saved as UTF-16, so it looked garbled.
- [E13](../errors-and-fixes.md#e13): a secret was shown on screen.

## What was learned

- Check the current folder before running a command.
- Save text files as UTF-8.
- Secrets live in `.env` or Colab Secrets, and are never printed.

## Navigation

Previous: none | [Home](../../README.md) | Next: [Stage 02: Data collection](../stage-02-data-collection/README.md)
