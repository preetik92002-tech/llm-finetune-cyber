"""Read-only checks of a finished training run. Nothing is trained or changed.

1. Dataset sizes before and after TRL's step "Dropping fully masked examples".
   An example is fully masked when its prompt alone already fills max_length
   tokens: the answer is cut away, so no token is left to learn from, and TRL
   drops it. Fewer examples means fewer steps (for example 744 instead of 750).
   The count is made with the real tokenizer and chat template, using the same
   config, seed and selection as train.py.
   With --trl the script also builds TRL's own SFTTrainer on the CPU (no GPU, no
   training) and prints len(trainer.train_dataset). This is the direct check.
2. File sizes inside an adapter folder (for example the folder on Drive), with
   the total, so it is clear what makes the folder large.

    python src/diagnose_run.py --config configs/qlora_05b.yaml
    python src/diagnose_run.py --config configs/qlora_05b.yaml --trl
    python src/diagnose_run.py --adapter-dir /content/drive/MyDrive/cyber-slm/qlora_05b
"""

import argparse
import math
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def steps_per_epoch(n_examples, batch_size, grad_accum):
    # The trainer makes ceil(n / batch) batches, and one optimizer step per grad_accum batches.
    return math.ceil(math.ceil(n_examples / batch_size) / grad_accum)


def check_dataset(config_path, use_trl):
    from transformers import AutoTokenizer
    from train import build_dataset, load_config

    cfg = load_config(config_path)
    dataset = build_dataset(cfg)
    tokenizer = AutoTokenizer.from_pretrained(cfg["model_name"])
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    max_length = cfg["max_length"]
    bs, ga = cfg["per_device_train_batch_size"], cfg["gradient_accumulation_steps"]
    epochs = cfg.get("num_train_epochs", 1)

    too_long = fully_masked = 0
    for row in dataset:
        prompt_ids = tokenizer.apply_chat_template(row["prompt"], add_generation_prompt=True, tokenize=True)
        full_ids = tokenizer.apply_chat_template(row["prompt"] + row["completion"], tokenize=True)
        too_long += len(full_ids) > max_length
        fully_masked += len(prompt_ids) >= max_length
    before, after = len(dataset), len(dataset) - fully_masked
    print("\n== Dataset check (own count) ==")
    print(f"examples before dropping:        {before}")
    print(f"longer than {max_length} tokens:          {too_long}")
    print(f"prompt alone fills {max_length} tokens:   {fully_masked}  (answer fully cut, so fully masked)")
    print(f"examples after dropping:         {after}")
    print(f"steps per epoch: before {steps_per_epoch(before, bs, ga)}, after {steps_per_epoch(after, bs, ga)}")
    print(f"total steps for {epochs} epochs: before {steps_per_epoch(before, bs, ga) * epochs}, "
          f"after {steps_per_epoch(after, bs, ga) * epochs}")

    if not use_trl:
        return
    # Direct check: let TRL prepare the data exactly as in training, on the CPU.
    # The model is loaded in float32 without 4-bit and without LoRA: the data step
    # does not depend on them. Nothing is trained and nothing is saved.
    from transformers import AutoModelForCausalLM
    from trl import SFTConfig, SFTTrainer

    model = AutoModelForCausalLM.from_pretrained(cfg["model_name"])
    args = SFTConfig(
        output_dir=tempfile.mkdtemp(prefix="diagnose_"),
        per_device_train_batch_size=bs,
        gradient_accumulation_steps=ga,
        num_train_epochs=epochs,
        max_length=max_length,
        completion_only_loss=True,
        packing=False,
        use_cpu=True,
        bf16=False,  # plain float32 on the CPU; set both so TRL's defaults do not pick one
        fp16=False,
        report_to="none",
        seed=cfg["seed"],
        data_seed=cfg["seed"],
    )
    trainer = SFTTrainer(model=model, args=args, train_dataset=dataset, processing_class=tokenizer)
    n = len(trainer.train_dataset)
    print("\n== Dataset check (TRL's own data step, CPU) ==")
    print(f"examples before: {before}, after TRL: {n}, dropped: {before - n}")
    print(f"steps per epoch: {steps_per_epoch(n, bs, ga)}, total: {steps_per_epoch(n, bs, ga) * epochs}")


def list_folder(folder):
    folder = Path(folder)
    if not folder.is_dir():
        raise SystemExit(f"Not a folder: {folder}")
    files, total = [], 0
    for root, _, names in os.walk(folder):
        for name in names:
            path = Path(root) / name
            size = path.stat().st_size
            files.append((size, path.relative_to(folder)))
            total += size
    print(f"\n== Files in {folder} (largest first) ==")
    for size, rel in sorted(files, reverse=True):
        print(f"{size / 1e6:10.1f} MB  {rel}")
    by_top = {}
    for size, rel in files:
        top = rel.parts[0] if len(rel.parts) > 1 else "(top level files)"
        by_top[top] = by_top.get(top, 0) + size
    print("\nBy top-level entry:")
    for top, size in sorted(by_top.items(), key=lambda kv: -kv[1]):
        print(f"{size / 1e6:10.1f} MB  {top}")
    print(f"\nTotal: {total / 1e6:.1f} MB in {len(files)} files")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", help="training config, for the dataset check")
    parser.add_argument("--trl", action="store_true", help="also run TRL's own data step on the CPU")
    parser.add_argument("--adapter-dir", help="folder whose file sizes are listed")
    args = parser.parse_args()
    if not args.config and not args.adapter_dir:
        raise SystemExit("Give --config, --adapter-dir, or both.")
    if args.config:
        check_dataset(args.config, args.trl)
    if args.adapter_dir:
        list_folder(args.adapter_dir)


if __name__ == "__main__":
    main()
