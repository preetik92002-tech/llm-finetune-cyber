# Stage 06: QLoRA training

**Status:** Done for the main run (`configs/qlora_05b.yaml`: one run, one seed, on a Colab Tesla T4).

## Goal

This stage fine-tunes `Qwen/Qwen2.5-0.5B-Instruct` on the severity data mixed with the ATT&CK data, for 2 epochs, with 4-bit QLoRA, and saves checkpoints to Google Drive.
A larger config (`configs/qlora_main.yaml`, the 1.5B model) exists but was not used.

## Concepts

- [Fine-tuning](../glossary.md#fine-tuning), [LoRA](../glossary.md#lora), [QLoRA](../glossary.md#qlora) and [quantization](../glossary.md#quantization): the base model is stored in 4 bits and only small adapters are trained.
- LoRA rank (`r`) is the adapter size. Alpha scales the adapter output. This run used rank 16 and alpha 32. [Stage 08](../stage-08-ablations/README.md) plans ranks 8, 16 and 32.
- An [epoch](../glossary.md#epoch) is one full pass over the training data.
- **Mixing two tasks.** 4,000 severity examples (up to 1,000 per class) and 2,000 ATT&CK examples, 6,000 in total. The ATT&CK cap keeps one task from drowning the other.
- **Loss on the answer only.** Each example is a prompt and a completion. The model is graded only on the completion.
- **Precision follows the GPU.** A T4 (compute capability 7.5) uses fp16 and the adapters are kept in float32 ([E17](../errors-and-fixes.md#e17), [E18](../errors-and-fixes.md#e18)).
- **Checkpoints and resume.** A checkpoint is saved every 100 steps, so a disconnect does not lose the run. `--resume` continues from the newest one. It must not be used on a run that has finished ([E23](../errors-and-fixes.md#e23)).
- [Overfitting](../glossary.md#overfitting): the training loss alone does not show it. The run has no validation loss. The checks in the [roadmap](../roadmap-advanced.md) look at the test files instead.

## Flowchart

```mermaid
flowchart LR
    A["severity_train.jsonl (up to 1,000 per class)"] --> D["Mix and shuffle (6,000 examples)"]
    B["attack_train.jsonl (2,000)"] --> D
    D --> E["4-bit Qwen2.5-0.5B-Instruct + LoRA r=16"]
    E --> F["Train 2 epochs, loss on answers only, fp16"]
    F --> G["Checkpoint every 100 steps on Drive"]
    F --> H["Adapter + loss log"]
```

## What the code does

- [configs/qlora_05b.yaml](../../configs/qlora_05b.yaml): model `Qwen/Qwen2.5-0.5B-Instruct`; LoRA r 16, alpha 32, dropout 0.05; learning rate 0.0002; 2 epochs; max length 512; batch 4 with 4 accumulation steps (16 examples per step); 30 warmup steps; up to 1,000 severity examples per class and 2,000 ATT&CK examples; a checkpoint every 100 steps (the newest 3 kept); no Hub upload.
- [src/train.py](../../src/train.py): everything comes from the YAML. `build_dataset()` selects and mixes the examples. It prints how many examples are longer than the max length, the mix of tasks and the plan. After 10 steps it prints a time estimate. It saves a log with the loss of every step.
- **Options:** `--max_steps N` (a test run in its own folder, results in `results/smoke/`), `--output_dir PATH` (for example a Drive folder), `--resume`. If the run in the output folder is already complete, `--resume` prints that and changes nothing.

## How to run

On Colab, in `notebooks/colab_main_run.ipynb` (cells 6 to 8), or:

```
python src/train.py --config configs/qlora_05b.yaml --max_steps 10
python src/train.py --config configs/qlora_05b.yaml --output_dir /content/drive/MyDrive/cyber-slm/qlora_05b
python src/train.py --config configs/qlora_05b.yaml --output_dir /content/drive/MyDrive/cyber-slm/qlora_05b --resume
```

1. The first command is a 10-step test. It writes to its own `_test10` folder and prints the estimated time of the full run.
2. The second is the real run.
3. The third continues from the newest checkpoint after a disconnect. **Do not run it after a finished run.** If you do, the script now says the run is complete and changes nothing.

## Results and metrics

| Item | Value |
|---|---|
| GPU and precision | Tesla T4, fp16 |
| Examples | 4,000 severity + 2,000 ATT&CK = 6,000 (50 longer than 512 tokens, cut at the end) |
| Optimizer steps | 744. The plan said 750. **Likely cause, not confirmed:** 50 severity examples are longer than 512 tokens, and in all 50 the prompt alone is already 512 tokens or more, so the whole answer is cut and every label token is masked. TRL's step "Dropping fully masked examples" (it appears in the log, but the log does not print how many it removed) would then remove them: 6,000 - 50 = 5,950 examples, 1,488 batches of 4, 372 steps per epoch, 744 for 2 epochs. The ablation run (1 epoch) also had 372 steps. The count of 50 comes from a read-only recount on the laptop with the cached tokenizer and the chat template written by hand, using the same seed and selection as `train.py` (it reproduces the logged 50 long examples, median 93 and longest 2,677 tokens). The direct check is notebook cell 1.11 (`src/diagnose_run.py --trl`, read-only, no training); its output is Pending. |
| Training time | 1746 s (the 10-step test estimated about 31 min) |
| Mean training loss | 0.5353 |
| Logged loss, first and last step | 2.613 and 0.4157 (moving average: first 50 steps 1.477, last 50 steps 0.307) |
| Steps with a `nan` gradient norm | 3 (steps 1, 3 and 16) |

Source: `results/train_qlora_05b_summary.json` (values from the text log) and `results/train_qlora_05b.json` (the loss of every step). The run time and mean loss in the second file were overwritten after the run ([E23](../errors-and-fixes.md#e23)), which is why the summary file exists. More detail: [metrics.md](../metrics.md#stage-06-qlora-training-main-run).

![Training loss](../images/training_loss.png)

## Why this works

### LoRA: rank, alpha and the adapted layers

**The idea.** Full fine-tuning changes every weight. LoRA keeps the weights frozen and learns a small change for some weight matrices. For a matrix with input size `d_in` and output size `d_out`, LoRA learns two thin matrices with `r` columns and `r` rows, so it trains `r x (d_in + d_out)` numbers instead of `d_in x d_out`. The learned change is multiplied by `alpha / r` before it is added.

**A worked example from this repo.** Rank 16, alpha 32 (so the scale is 32 / 16 = 2), on the 7 projection layers of each of the 24 transformer layers. With the model's sizes (hidden size 896, key and value size 128, MLP size 4,864, taken from the model's configuration):

| Layer | `d_in` + `d_out` | LoRA parameters (x 16) |
|---|---|---|
| q_proj, o_proj | 896 + 896 | 28,672 each |
| k_proj, v_proj | 896 + 128 | 16,384 each |
| gate_proj, up_proj, down_proj | 896 + 4,864 | 92,160 each |
| One transformer layer | | 366,592 |
| 24 layers | | **8,798,208** |

8,798,208 is exactly the trainable count printed in the training log. The log also shows 136,206,208 non-quantized parameters and 178,913,280 bytes of 4-bit weights (two weights per byte, so 357,826,560 weights). The base has 494,032,768 parameters in total, so the adapter trains 1.78% of them (computed).

### 4-bit NF4 and float32 adapters

**The idea.** The frozen base is stored in 4-bit NF4, a 4-bit format whose 16 levels are spaced for the bell-shaped spread of neural network weights. The math is still done in 16 bits: each weight is turned back into fp16 when it is used. The adapter is what changes, so it is kept in float32. In 16-bit numbers a small update can round away to nothing.

**A worked example from this repo.** The 357,826,560 quantized weights take 178.9 MB in 4 bits, against 715.7 MB in fp16 (computed). The 8,798,208 adapter parameters take 35.2 MB in float32 (computed). In the first T4 run the adapters were created as bfloat16, which broke fp16 gradient clipping. They are now cast to float32 and the log shows `{'float32': 8798208}` before training ([E18](../errors-and-fixes.md#e18)).

### fp16 loss scaling and the `nan` gradient norm

**The idea.** fp16 cannot hold very small numbers, so small gradients would become 0. Mixed-precision training multiplies the loss by a large scale before the backward pass and divides the gradients by it afterwards. If any gradient overflows (becomes infinite or not a number), that step is skipped and the scale is lowered. A skipped step logs `grad_norm: nan`.

**A worked example from this repo.** Steps 1, 3 and 16 of the main run logged `grad_norm: nan`. On each of them the learning rate did not move on the next step (step 1 and step 2 both show 0, step 3 and step 4 both show 0.0000067, step 16 and step 17 both show 0.0000867). That matches skipped optimizer steps while the scale settled. It was not confirmed in the code. After step 16 no step was skipped.

### The learning-rate schedule

**The idea.** A short warmup starts the rate at 0 and raises it, so the first large and noisy gradients do not push the adapter too far. Then a cosine schedule lowers it smoothly to almost 0 by the end.

**A worked example from this repo.** From the loss log of the main run:

| Step | Learning rate | What is happening |
|---|---|---|
| 1 | 0 | start of warmup |
| 15 | 0.000080 | warmup: about +0.0000067 per step (0.0002 / 30) |
| 34 | 0.000200 | peak, after 30 warmup steps; the 3 skipped steps delay it |
| 100 | 0.000196 | cosine decay starts slowly |
| 372 | 0.000108 | end of epoch 1, near the middle of the decay |
| 500 | 0.000054 | |
| 744 | 0.000000015 | end of the run |

The loss fell from 2.613 at step 1 to 0.4157 at step 744. The mean of the first 50 logged losses is 1.477, the mean of the last 50 is 0.307.

**Common mistakes.**
- Thinking alpha is a learning rate. It only scales the adapter output (alpha / r).
- Keeping trainable weights in 16 bits under fp16 mixed precision.
- Reading a falling training loss as proof of a good model. It says nothing about new examples: the severity scores of this run are below the TF-IDF baseline.
- Running `--resume` on a finished run. It used to overwrite the result file ([E23](../errors-and-fixes.md#e23)).

## Errors faced in this stage

- [E09](../errors-and-fixes.md#e09): the training stack is for Colab, not the laptop.
- [E17](../errors-and-fixes.md#e17): the T4 has no bf16 support. Precision now follows the GPU.
- [E18](../errors-and-fixes.md#e18): trainable parameters in bfloat16 broke fp16 gradient clipping. They are cast to float32 before training.
- [E22](../errors-and-fixes.md#e22): setup of the Colab session and the warnings of the new package versions.
- [E23](../errors-and-fixes.md#e23): a resume of the finished run overwrote the result file.

## What was learned

- QLoRA makes a 0.5B model trainable on a free T4 in under half an hour for 6,000 examples.
- The 10-step test gave an estimate (about 31 min) close to the real time (1746 s), so the test is worth its 25 seconds.
- A resume option needs a guard: running it on a finished run must not change anything.
- A training loss that goes down (2.6 at the start, about 0.3 at the end) says nothing about how good the answers are. The evaluation does that ([stage 07](../stage-07-evaluation/README.md)).

## Navigation

Previous: [Stage 05: Smoke test](../stage-05-smoke-test/README.md) | [Home](../../README.md) | Next: [Stage 07: Evaluation](../stage-07-evaluation/README.md)
