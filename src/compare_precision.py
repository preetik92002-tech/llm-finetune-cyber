"""Compare 4-bit and fp16 inference of the fine-tuned model on the SAME test examples.

For each precision it loads the base model, attaches the adapter, answers the same N severity
questions with greedy decoding, and measures:
  - accuracy and macro-F1
  - peak GPU memory in MB (torch.cuda.max_memory_allocated, includes the model weights)
  - speed in generated tokens per second

Speed notes: one warm-up batch is run first and not counted. The number of generated tokens is
counted by tokenizing the decoded answers, so it is close to, not exactly, the real count. The
numbers depend on the GPU and on what else runs on it, so compare them only inside one run of
this script.

Usage:
    python src/compare_precision.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter /content/drive/MyDrive/cyber-slm/qlora_05b
Output: results/precision_compare.json
"""

import argparse
import gc
import json
import time
from argparse import Namespace
from pathlib import Path

import torch

import evaluate as ev

ROOT = Path(__file__).resolve().parent.parent


def run_one(label, no_4bit, args, rows):
    """Load the model in one precision, answer all rows, return the numbers."""
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    load_args = Namespace(model=args.model, mode="fine-tuned", adapter=args.adapter, no_4bit=no_4bit)
    model, tokenizer = ev.load_model(load_args)
    chats = [ev.build_messages(r["prompt"], []) for r in rows]

    ev.generate(model, tokenizer, chats[: args.batch_size], args.batch_size, args.max_new_tokens)  # warm-up, not counted
    torch.cuda.synchronize()
    start = time.perf_counter()
    outputs = ev.generate(model, tokenizer, chats, args.batch_size, args.max_new_tokens)
    torch.cuda.synchronize()
    seconds = time.perf_counter() - start

    new_tokens = sum(len(tokenizer(o, add_special_tokens=False)["input_ids"]) for o in outputs)
    golds = [r["gold"].upper() for r in rows]
    preds = [ev.parse_severity(o) for o in outputs]
    metrics = ev.severity_metrics(golds, preds)
    result = {
        "precision": label, "n": len(rows), "accuracy": metrics["accuracy"], "macro_f1": metrics["macro_f1"],
        "unparseable": metrics["unparseable"],
        "peak_gpu_memory_mb": torch.cuda.max_memory_allocated() / 1e6,
        "seconds": seconds, "generated_tokens_approx": new_tokens, "tokens_per_second_approx": new_tokens / seconds,
        "outputs": outputs,
    }
    print(f"{label}: accuracy {result['accuracy']:.3f}, macro-F1 {result['macro_f1']:.3f}, "
          f"peak memory {result['peak_gpu_memory_mb']:.0f} MB, {result['tokens_per_second_approx']:.1f} tokens/s")
    del model, tokenizer
    gc.collect()
    torch.cuda.empty_cache()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--test-file", default=str(ev.PROCESSED / "severity_test.jsonl"))
    parser.add_argument("--n", type=int, default=300, help="how many test examples (the same for both precisions)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=32)
    args = parser.parse_args()

    ev.check_adapter_matches_model(args.adapter, args.model)
    if not torch.cuda.is_available():
        raise SystemExit("A CUDA GPU is needed.")
    rows = ev.load_test_rows(args.test_file, args.n, args.seed)

    results = {"model": args.model, "adapter": args.adapter, "test_file": Path(args.test_file).name,
               "seed": args.seed, "gpu": torch.cuda.get_device_name(),
               "runs": [run_one("4-bit (nf4)", False, args, rows), run_one("fp16", True, args, rows)]}
    same = sum(a == b for a, b in zip(results["runs"][0]["outputs"], results["runs"][1]["outputs"]))
    results["identical_outputs_between_precisions"] = same
    print(f"Identical outputs between the two precisions: {same} of {len(rows)}")
    out = ROOT / "results" / "precision_compare.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
