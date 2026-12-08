"""Merge the LoRA adapter into the base model and check that nothing changes.

A merged model is one set of weights (no separate adapter). It is easier to ship. This
script checks that the merged model gives the same answers as base model + adapter.

Steps (all on the GPU, fp16, greedy decoding):
  1. load the base model in fp16 and attach the adapter (not merged)
  2. report the trainable parameters and the adapter size on disk
  3. answer N test questions with base + adapter
  4. merge the adapter into the base weights
  5. answer the same questions with the merged model
  6. compare: how many outputs are identical, how many parsed labels are identical, and the
     accuracy of both

Note: the adapter was trained on a 4-bit base model, and here it is merged into an fp16 base.
Small differences are possible and are exactly what this check measures. The 4-bit versus
fp16 comparison is a separate script (src/compare_precision.py).

Usage:
    python src/merge_and_check.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter /content/drive/MyDrive/cyber-slm/qlora_05b
Output: results/merge_check.json
"""

import argparse
import json
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

import evaluate as ev  # the same prompts, parsing and metrics as the main evaluation

ROOT = Path(__file__).resolve().parent.parent


def folder_size_bytes(folder):
    return sum(f.stat().st_size for f in Path(folder).rglob("*") if f.is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--test-file", default=str(ev.PROCESSED / "severity_test.jsonl"))
    parser.add_argument("--n", type=int, default=200, help="how many test examples to compare")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=32)
    args = parser.parse_args()

    ev.check_adapter_matches_model(args.adapter, args.model)  # stop early if adapter and model do not match
    if not torch.cuda.is_available():
        raise SystemExit("A CUDA GPU is needed.")

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"
    tokenizer.truncation_side = "left"

    rows = ev.load_test_rows(args.test_file, args.n, args.seed)
    chats = [ev.build_messages(r["prompt"], []) for r in rows]
    golds = [r["gold"].upper() for r in rows]

    # 1. base (fp16) + adapter. is_trainable=True only so that the parameter count shows the adapter.
    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float16, device_map={"": 0})
    model = PeftModel.from_pretrained(base, args.adapter, is_trainable=True)
    trainable, total = model.get_nb_trainable_parameters()
    model.eval()
    print(f"Trainable parameters: {trainable:,} of {total:,} ({100 * trainable / total:.2f}%)")

    # 2. adapter size on disk
    adapter_bytes = folder_size_bytes(args.adapter)
    print(f"Adapter folder size: {adapter_bytes / 1e6:.1f} MB")

    # 3. answers with base + adapter
    out_adapter = ev.generate(model, tokenizer, chats, args.batch_size, args.max_new_tokens)

    # 4. merge, 5. answers with the merged model
    merged = model.merge_and_unload()
    merged.eval()
    out_merged = ev.generate(merged, tokenizer, chats, args.batch_size, args.max_new_tokens)

    # 6. compare
    parsed_a = [ev.parse_severity(o) for o in out_adapter]
    parsed_m = [ev.parse_severity(o) for o in out_merged]
    n = len(rows)
    result = {
        "model": args.model, "adapter": args.adapter, "test_file": Path(args.test_file).name, "n": n, "seed": args.seed,
        "trainable_parameters": trainable, "all_parameters_fp16_base": total,
        "trainable_percent": 100 * trainable / total,
        "adapter_folder_bytes": adapter_bytes,
        "identical_outputs": sum(a == m for a, m in zip(out_adapter, out_merged)),
        "identical_labels": sum(a == m for a, m in zip(parsed_a, parsed_m)),
        "accuracy_adapter": sum(p == g for p, g in zip(parsed_a, golds)) / n,
        "accuracy_merged": sum(p == g for p, g in zip(parsed_m, golds)) / n,
        "examples_that_differ": [{"id": r["id"], "adapter": a, "merged": m}
                                 for r, a, m in zip(rows, out_adapter, out_merged) if a != m][:10],
    }
    print(f"Identical outputs: {result['identical_outputs']} of {n}; identical labels: {result['identical_labels']} of {n}")
    print(f"Accuracy adapter {result['accuracy_adapter']:.3f}, merged {result['accuracy_merged']:.3f}")
    out = ROOT / "results" / "merge_check.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
