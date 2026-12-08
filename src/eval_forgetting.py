"""Forgetting check: does fine-tuning on cyber data hurt general knowledge?

The same 300 multiple-choice science questions (ARC-Easy, test split, fixed seed) are asked to
  - the base model, and
  - the fine-tuned model (base + adapter),
with identical settings: 4-bit loading, greedy decoding, same batch size and output length.
The questions have nothing to do with CVEs, so a clear drop in accuracy after fine-tuning
suggests that the model "forgot" something. A small difference on 300 questions may be noise,
so the script also gives a McNemar exact test (paired, on the same questions).

Dataset: allenai/ai2_arc, config ARC-Easy, split test (2,376 questions). The dataset card says
CC BY-SA 4.0. It is downloaded by the `datasets` package on Colab. Nothing is stored in this repo.

Prompt: the question and the options A, B, C, D (as many as the question has), then "Answer
with the letter only." The first letter in the answer is the prediction. Answers without a
letter count as wrong.

Usage:
    python src/eval_forgetting.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter /content/drive/MyDrive/cyber-slm/qlora_05b
Output: results/forgetting_arc_easy.json and results/forgetting_arc_easy_predictions.jsonl
"""

import argparse
import gc
import json
import random
import re
from argparse import Namespace
from pathlib import Path

import evaluate as ev
from significance import mcnemar_exact

ROOT = Path(__file__).resolve().parent.parent
LETTERS = "ABCDE"
SYSTEM = "You are a helpful assistant. Answer the multiple-choice question with only the letter of the correct answer."
LETTER_RE = re.compile(r"\b([A-E])\b")


def build_question(item):
    """One ARC item -> (chat messages, gold letter). Options are lettered by position."""
    labels, texts = item["choices"]["label"], item["choices"]["text"]
    options = "\n".join(f"{LETTERS[i]}. {t}" for i, t in enumerate(texts))
    user = f"{item['question']}\n{options}\nAnswer with the letter only."
    gold = LETTERS[labels.index(item["answerKey"])]  # the dataset uses A-D or 1-4; position is safer
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], gold


def parse_letter(text):
    m = LETTER_RE.search(text.upper())
    return m.group(1) if m else None


def answer_all(model_args, chats, args):
    """Load one model, answer all chats, free the memory. Returns the raw outputs."""
    import torch

    model, tokenizer = ev.load_model(model_args)
    outputs = ev.generate(model, tokenizer, chats, args.batch_size, args.max_new_tokens)
    del model, tokenizer
    gc.collect()
    torch.cuda.empty_cache()
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=8)
    args = parser.parse_args()

    ev.check_adapter_matches_model(args.adapter, args.model)
    from datasets import load_dataset

    data = load_dataset("allenai/ai2_arc", "ARC-Easy", split="test")
    picked = random.Random(args.seed).sample(range(len(data)), args.n)  # same questions for both models
    items = [data[i] for i in picked]
    built = [build_question(item) for item in items]
    chats, golds = [b[0] for b in built], [b[1] for b in built]

    outputs = {
        "base": answer_all(Namespace(model=args.model, mode="zero-shot", adapter=None, no_4bit=False), chats, args),
        "finetuned": answer_all(Namespace(model=args.model, mode="fine-tuned", adapter=args.adapter, no_4bit=False), chats, args),
    }
    preds = {k: [parse_letter(o) for o in v] for k, v in outputs.items()}
    correct = {k: [p == g for p, g in zip(v, golds)] for k, v in preds.items()}
    b, c, p_value = mcnemar_exact(correct["finetuned"], correct["base"])
    result = {
        "dataset": "allenai/ai2_arc ARC-Easy test", "n": args.n, "seed": args.seed, "model": args.model, "adapter": args.adapter,
        "settings": {"batch_size": args.batch_size, "max_new_tokens": args.max_new_tokens, "four_bit": True, "decoding": "greedy"},
        "base": {"accuracy": sum(correct["base"]) / args.n, "unparseable": sum(p is None for p in preds["base"])},
        "finetuned": {"accuracy": sum(correct["finetuned"]) / args.n, "unparseable": sum(p is None for p in preds["finetuned"])},
        "mcnemar_exact": {"finetuned_right_base_wrong": b, "finetuned_wrong_base_right": c, "p_value": p_value},
    }
    result["accuracy_change_finetuned_minus_base"] = result["finetuned"]["accuracy"] - result["base"]["accuracy"]
    print(f"Base accuracy {result['base']['accuracy']:.3f}, fine-tuned {result['finetuned']['accuracy']:.3f}, "
          f"change {result['accuracy_change_finetuned_minus_base']:+.3f}, McNemar p={p_value:.4f}")
    out = ROOT / "results" / "forgetting_arc_easy.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    with open(ROOT / "results" / "forgetting_arc_easy_predictions.jsonl", "w", encoding="utf-8") as f:
        for item, gold, ob, of in zip(items, golds, outputs["base"], outputs["finetuned"]):
            f.write(json.dumps({"id": item["id"], "gold": gold, "base_raw": ob, "finetuned_raw": of}) + "\n")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
