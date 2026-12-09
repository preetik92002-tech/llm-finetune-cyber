# Stage 05: Smoke test

**Status:** Done. The smoke test ran on a Tesla T4 on Colab (log: [results/smoke/smoke_test_log.txt](../../results/smoke/smoke_test_log.txt)). It is a code check, not a result.

## Goal

This stage runs a very small training job (50 examples, 20 steps) to check that the whole path works: data, model loading, training and saving an adapter.
It says nothing about model quality. It only finds setup problems before the long run.

## Concepts

- A [smoke test](../glossary.md#smoke-test) checks that things run, not that they are good.
- [Fine-tuning](../glossary.md#fine-tuning) with [QLoRA](../glossary.md#qlora): the base model is stored in 4 bits ([quantization](../glossary.md#quantization)) and only small [LoRA](../glossary.md#lora) adapters are trained on top. That is how a 0.5B model trains on a free Colab GPU.
- Loss only on the answer: the training example has a prompt (system and user messages) and a completion (the assistant answer). The model is graded only on the completion.
- This needs a CUDA GPU, so it runs on Google Colab, not on the laptop ([E09](../errors-and-fixes.md#e09)).

## Flowchart

```mermaid
flowchart LR
    A["severity_train.jsonl"] --> B["Take 50 examples (fixed seed)"]
    B --> C["Load Qwen2.5-0.5B-Instruct in 4-bit"]
    C --> D["Add LoRA adapters"]
    D --> E["Train 20 steps"]
    E --> F["Save the adapter to outputs/smoke_test"]
    E --> G["Save the loss log to results/train_smoke_test.json"]
```

## What the code does

- [configs/smoke_test.yaml](../../configs/smoke_test.yaml): model `Qwen/Qwen2.5-0.5B-Instruct`, 50 samples, 20 steps, max length 512, batch size 2 with 4 gradient accumulation steps (8 examples per step), learning rate 0.0002, LoRA rank 16 and alpha 32, seed 42.
- [src/train.py](../../src/train.py): reads a YAML config, loads the chat JSONL and turns each example into prompt and completion. It loads the model in 4-bit NF4, adds LoRA with PEFT, and trains with TRL's `SFTTrainer` with `completion_only_loss=True`. It logs to Weights and Biases only if `WANDB_API_KEY` is set. It saves the adapter and a loss log in `results/train_<name>.json`. Every training argument has a comment in the file.
- [notebooks/run_on_colab.ipynb](../../notebooks/run_on_colab.ipynb): clones the repo, installs `requirements-train.txt`, reads the tokens from Colab Secrets and runs the smoke test.

## How to run

On Google Colab with a GPU runtime, open the notebook and run all cells. Or, in a Colab terminal:

```
pip install -r requirements-train.txt
python src/train.py --config configs/smoke_test.yaml
```

The Colab notebook clones the repo from GitHub, so `data/processed/severity_train.jsonl` (7,343 examples, see [metrics](../metrics.md)) must be committed and pushed first. `train.py` stops with a clear message if the file has no examples.

## Results and metrics

Values from the log. They describe a 50-example test of the code and must never be reported as results.

| Item | Value |
|---|---|
| GPU and precision | Tesla T4 (compute capability 7.5), fp16 |
| Examples and steps | 50 examples, 20 steps |
| Training loss, first and last logged step | 0.46 and 0.2003 (noisy: 50 examples) |
| Mean training loss of the run | 0.4215 |
| Run time | 48.58 s |
| Gradient norm | `nan` in two of the first logged steps (the fp16 loss scaler may have skipped them; not confirmed). It was a number in all later steps. |
| Trainable parameters by dtype before the float32 cast | 8,798,208 in bfloat16 (the LoRA adapters). After the cast: 8,798,208 in float32 ([E18](../errors-and-fixes.md#e18)) |
| Adapter saved | Yes, in the Colab output folder (not part of this repository) |

The loss chart `docs/images/training_loss.png` is created by `python src/make_figures.py` after a training run.

## Why this works

### Tokenization and chat templates

**The idea.** A language model reads tokens, not words. The tokenizer cuts text into tokens. An instruct model like `Qwen2.5-0.5B-Instruct` was trained on conversations in one fixed format, its chat template. The template wraps every message in role markers (for Qwen, `<|im_start|>system ... <|im_end|>`, then the user turn, then the assistant turn). `apply_chat_template(..., add_generation_prompt=True)` ends the text with the start of an assistant turn, so the model continues as the assistant. Training and evaluation use the same template, so the model sees the same format at both times.

**A worked example from this repo.** The length check of the main run counts tokens after the chat template is applied: the median example is 93 tokens and the longest is 2,677. With `max_length: 512`, 50 of 6,000 examples are longer and are cut at the end.

### Label masking (loss only on the answer)

**The idea.** Each example is a prompt (system and user messages) and a completion (the assistant answer). With `completion_only_loss=True` the loss is computed only on the completion tokens. The prompt tokens are masked out. The model is trained to produce the label, not to repeat the CVE description.

**A worked example from this repo.** A training line has a system message, a user message that starts with `CVE description:` and an assistant answer such as `MEDIUM`. The median example is 93 tokens, and the answer is one short label at the end. Without masking, most of the loss would come from predicting the description. With masking, all of it comes from the label.

**Common mistakes.**
- Using a different prompt format at test time than in training.
- Training on the full text, so the model spends its capacity on copying descriptions.
- Forgetting that cutting a long example at the end removes the answer, which is the only part the loss uses.
- Reading a smoke test as a result. Its 50 examples and 20 steps test the code, nothing else.

## Errors faced in this stage

- [E09](../errors-and-fixes.md#e09): the training packages are not installed on the laptop, which has no GPU.
- [E17](../errors-and-fixes.md#e17): bf16 was chosen on a T4, which only supports fp16. `train.py` now picks the precision from the GPU's compute capability and prints it at the start.
- [E18](../errors-and-fixes.md#e18): trainable parameters were still bfloat16 in an fp16 run. `train.py` now prints the dtypes, casts the trainable parameters to float32 and asserts none is 16-bit.
- [E19](../errors-and-fixes.md#e19): the time estimate ignored `max_steps`. It now reads the run's real step total.

## What was learned

- Plan where each stage runs before writing code.
- A smoke test has to be small and fixed (seed, sample count), so a failure points to the setup and not to randomness.

## Navigation

Previous: [Stage 04: Dataset building](../stage-04-dataset-building/README.md) | [Home](../../README.md) | Next: [Stage 06: QLoRA training](../stage-06-qlora-training/README.md)
