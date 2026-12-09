"""Upload the trained LoRA adapter and the model card to the Hugging Face Hub.

Checks first, so a half-finished upload does not happen:
  - HF_TOKEN is set
  - the adapter folder holds adapter_config.json and adapter weights
  - MODEL_CARD.md has no "TODO" left (override with --allow-todo)

Only two files of the adapter folder are uploaded: adapter_config.json and
adapter_model.safetensors. The card is uploaded as the repo's README.md. Nothing else goes:
not the checkpoint-* subfolders, not the optimizer state, not the tokenizer files and not the
training log. (The adapter folder of the main run is 244.0 MB on Drive, much more than the
adapter weights, so an allow-list is safer than a list of files to skip.)

Usage:
    python src/upload_to_hub.py --adapter outputs/qlora_05b --repo-id your-name/cyber-slm-qlora
"""

import argparse
import os
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parent.parent
# The only files of the adapter folder that go to the Hub. Everything else stays on Drive.
UPLOAD_FILES = ["adapter_config.json", "adapter_model.safetensors"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--adapter", default="outputs/qlora_05b", help="adapter folder (relative to the repo root)")
    p.add_argument("--repo-id", required=True, help="e.g. your-name/cyber-slm-qlora")
    p.add_argument("--card", default="MODEL_CARD.md")
    p.add_argument("--public", action="store_true", help="make the repo public (default: private)")
    p.add_argument("--allow-todo", action="store_true", help="upload even if the card still has TODO markers")
    args = p.parse_args()

    # ---- Checks ----
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Set the HF_TOKEN environment variable (a Hugging Face token with write access).")

    adapter = ROOT / args.adapter
    if not (adapter / "adapter_config.json").exists():
        raise SystemExit(f"No adapter found in {adapter} (adapter_config.json is missing). Train first.")
    missing = [f for f in UPLOAD_FILES if not (adapter / f).exists()]
    if missing:
        raise SystemExit(f"Missing in {adapter}: {', '.join(missing)}. Both files are needed for the upload.")
    sizes = {f: (adapter / f).stat().st_size for f in UPLOAD_FILES}
    print("Files to upload:", ", ".join(f"{f} ({s / 1e6:.1f} MB)" for f, s in sizes.items()))

    card = ROOT / args.card
    if not card.exists():
        raise SystemExit(f"{card} not found.")
    todos = card.read_text(encoding="utf-8").count("TODO")
    if todos and not args.allow_todo:
        raise SystemExit(f"{card.name} still has {todos} TODO markers. Fill them with real values, or pass --allow-todo.")

    # ---- Upload ----
    api = HfApi(token=token)
    api.create_repo(args.repo_id, private=not args.public, exist_ok=True)  # private unless --public
    for name in UPLOAD_FILES:
        api.upload_file(path_or_fileobj=str(adapter / name), path_in_repo=name, repo_id=args.repo_id)
    api.upload_file(path_or_fileobj=str(card), path_in_repo="README.md", repo_id=args.repo_id)
    print(f"Uploaded to https://huggingface.co/{args.repo_id} ({'public' if args.public else 'private'})")


if __name__ == "__main__":
    main()
