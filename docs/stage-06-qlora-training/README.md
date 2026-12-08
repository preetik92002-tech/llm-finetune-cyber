# Stage 06: QLoRA training

**Status:** In progress. The config and script are written. The main training has not run yet.

## Goal

This stage fine-tunes `Qwen/Qwen2.5-1.5B-Instruct` on the severity data mixed with the ATT&CK data, for 2 epochs, and saves checkpoints to a Hugging Face Hub repo.
The two tasks are balanced with a cap on the ATT&CK examples.

## Concepts

- [QLoRA](../glossary.md#qlora): a 4-bit base model plus small [LoRA](../glossary.md#lora) adapters. Only the adapters are trained and saved.
- LoRA rank (`r`) is the adapter size. Alpha scales the adapter output. A bigger rank can learn more and needs more memory. Stage 08 tests ranks 8, 16 and 64.
- An [epoch](../glossary.md#epoch) is one full pass over the training data.
- Mixing two tasks: the ATT&CK file is much larger than the severity file can be, so `max_attack_samples` caps it. Then neither task drowns the other.
- Checkpoints every N steps, pushed to the Hub, mean a Colab disconnect does not lose the whole run.
- [Overfitting](../glossary.md#overfitting): watch the validation results, not only the training loss.

## Flowchart

```mermaid
flowchart LR
    A["severity_train.jsonl"] --> D["Mix and shuffle"]
    B["attack_train.jsonl (capped)"] --> D
    D --> E["4-bit Qwen2.5-1.5B-Instruct + LoRA r=16"]
    E --> F["Train 2 epochs, loss on answers only"]
    F --> G["Checkpoint every 100 steps, pushed to the Hub"]
    F --> H["Final adapter + loss log"]
```

## What the code does

- [configs/qlora_main.yaml](../../configs/qlora_main.yaml): model `Qwen/Qwen2.5-1.5B-Instruct`; LoRA r 16, alpha 32, dropout 0.05; learning rate 0.0002; 2 epochs; max length 768; batch 4 with 4 accumulation steps; 30 warmup steps; up to 4000 ATT&CK examples; a checkpoint every 100 steps (the newest 3 kept locally); `push_to_hub: true`. The line `hub_model_id` holds a placeholder that must be changed to the real Hub repo name.
- [src/train.py](../../src/train.py): the same script as the smoke test. `build_dataset()` loads the severity file, adds the ATT&CK file if `attack_file` is set, caps each, mixes and shuffles with a fixed seed. Everything comes from the YAML. It stops early if `push_to_hub` is on but `HF_TOKEN` or `hub_model_id` is missing.

## How to run

On Colab, after the smoke test works. For a **free T4 with limited time** use [configs/qlora_05b.yaml](../../configs/qlora_05b.yaml) (0.5B model, about 4,000 severity and 2,000 ATT&CK examples, 2 epochs, max length 512):

```
python src/train.py --config configs/qlora_05b.yaml --max_steps 10
python src/train.py --config configs/qlora_05b.yaml --output_dir /content/drive/MyDrive/cyber-slm/qlora_05b
python src/train.py --config configs/qlora_05b.yaml --output_dir /content/drive/MyDrive/cyber-slm/qlora_05b --resume
```

The notebook `notebooks/colab_main_run.ipynb` runs these steps for you (see the [run sheet](../run-sheet.md)).

1. The first command is a 10-step test. It writes to its own `_test10` folder and prints the estimated time of the full run after step 10.
2. The second is the real run. Checkpoints are saved every 100 steps to the Drive folder (the newest 3 are kept).
3. The third continues from the newest checkpoint after a disconnect. Use the same config and data.

`train.py` also prints how many examples are longer than the max length. The larger run uses `configs/qlora_main.yaml`:

```
python src/train.py --config configs/qlora_main.yaml
```

`HF_TOKEN` must be set (Colab Secrets). Copy `results/train_qlora_main.json` back into the repo afterwards, then run `python src/make_figures.py`.

## Results and metrics

| Item | Value |
|---|---|
| Final training loss | Pending |
| Training time | Pending |
| GPU | Pending |
| Examples used (severity / ATT&CK) | Pending |
| Checkpoints on the Hub | Pending |

## Errors faced in this stage

- [E09](../errors-and-fixes.md#e09): the training stack is for Colab, not the laptop.
- [E17](../errors-and-fixes.md#e17): the T4 has no bf16 support. Precision now follows the GPU (fp16 below compute capability 8, bf16 from 8).
- [E18](../errors-and-fixes.md#e18): trainable parameters in bfloat16 broke fp16 gradient clipping. They are now cast to float32 before training.

## What was learned

- QLoRA makes a 1.5B model trainable on a small GPU because only the adapters are trained.
- Settings in a YAML file make a run repeatable and easy to compare in ablations.
- The balance between tasks is a setting, not an accident.

## Navigation

Previous: [Stage 05: Smoke test](../stage-05-smoke-test/README.md) | [Home](../../README.md) | Next: [Stage 07: Evaluation](../stage-07-evaluation/README.md)
