"""Check that the dataset files did not change after you rebuild them.

The training and test files in data/processed/ must stay the same, or results from
different runs cannot be compared. This script lists, for every
severity_*.jsonl and attack_*.jsonl file, the number of lines and the SHA-256 hash.
A hash is a fingerprint of the file. If one byte changes, the fingerprint changes.

Three ways to use it (run them from the project folder):

    python src/check_dataset_unchanged.py             only print the lines and hashes
    python src/check_dataset_unchanged.py --save      BEFORE you rebuild: save the hashes
                                                      and a copy of the files in data/backup/
    python src/check_dataset_unchanged.py --compare   AFTER you rebuild: compare with the saved hashes

Nothing is overwritten. --save refuses to run if a backup already exists (add --force to
replace it on purpose). --compare only reads files. If a file changed, it says so and
prints the command to go back to your saved copy.
"""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
PATTERNS = ("severity_*.jsonl", "attack_*.jsonl")  # the files that training and evaluation use


def sha256_and_lines(path):
    """Return (sha256 hex, number of lines). The file is read in small pieces, so memory stays low."""
    digest, lines, last = hashlib.sha256(), 0, b""
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
            lines += chunk.count(b"\n")
            last = chunk
    if last and not last.endswith(b"\n"):
        lines += 1  # the last line has no newline at its end
    return digest.hexdigest(), lines


def scan(processed):
    """Fingerprint every dataset file in the processed folder."""
    found = {}
    for pattern in PATTERNS:
        for path in sorted(processed.glob(pattern)):
            sha, lines = sha256_and_lines(path)
            found[path.name] = {"lines": lines, "sha256": sha}
    return found


def print_table(found):
    print(f"{'file':<32}{'lines':>8}  sha256")
    for name, info in found.items():
        print(f"{name:<32}{info['lines']:>8}  {info['sha256']}")


def main():
    parser = argparse.ArgumentParser(description="Compare dataset files before and after a rebuild.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--save", action="store_true", help="save hashes and a copy of the files in data/backup/")
    group.add_argument("--compare", action="store_true", help="compare the files now with the saved hashes")
    parser.add_argument("--force", action="store_true", help="with --save: replace an existing backup")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="project folder (default: this project)")
    args = parser.parse_args()

    root = Path(args.root)
    processed = root / "data" / "processed"
    backup = root / "data" / "backup"
    manifest = backup / "manifest.json"
    backup_files = backup / "processed"

    found = scan(processed)
    if not found:
        raise SystemExit(f"No severity_*.jsonl or attack_*.jsonl files in {processed}.")

    # ---- Just print ----
    if not args.save and not args.compare:
        print_table(found)
        return

    # ---- Save: hashes plus a copy of the files ----
    if args.save:
        if manifest.exists() and not args.force:
            raise SystemExit(f"A backup already exists in {backup}. I did not touch it. "
                             f"Use --force only if you want to replace it.")
        backup_files.mkdir(parents=True, exist_ok=True)
        for name in found:
            shutil.copy2(processed / name, backup_files / name)
        manifest.write_text(json.dumps(found, indent=2), encoding="utf-8")
        print_table(found)
        print(f"\nSaved the hashes to {manifest}")
        print(f"Saved a copy of {len(found)} files to {backup_files}")
        print("Now you can rebuild. Afterwards run: python src/check_dataset_unchanged.py --compare")
        return

    # ---- Compare ----
    if not manifest.exists():
        raise SystemExit(f"No saved hashes in {manifest}. Run with --save BEFORE you rebuild.")
    saved = json.loads(manifest.read_text(encoding="utf-8"))
    changed = False
    print(f"{'file':<32}{'result':<10}details")
    for name in sorted(set(saved) | set(found)):
        if name not in found:
            print(f"{name:<32}{'MISSING':<10}the file was there before and is gone now")
            changed = True
        elif name not in saved:
            print(f"{name:<32}{'NEW':<10}{found[name]['lines']} lines, not in the saved list")
            changed = True
        elif found[name]["sha256"] == saved[name]["sha256"]:
            print(f"{name:<32}{'SAME':<10}{found[name]['lines']} lines")
        else:
            print(f"{name:<32}{'CHANGED':<10}lines {saved[name]['lines']} -> {found[name]['lines']}")
            changed = True

    if changed:
        print("\nThe dataset is NOT the same as before. The splits or the samples changed.")
        print("Results from before and after this change must not be compared with each other.")
        print(f"Your earlier files are still safe in {backup_files}")
        print("To go back to them (PowerShell):")
        print(r"    Copy-Item data\backup\processed\*.jsonl data\processed\ -Force")
        sys.exit(1)
    print("\nAll files are the same as before.")


if __name__ == "__main__":
    main()
