"""Step 1 - Download the source dataset (Rekhta catalogue scraped to JSON) from Hugging Face.

Dataset: https://huggingface.co/datasets/Pranjalya/ghazals-nazms-shers-rekhta (MIT licence).
Only the 'top poets' files plus the all-poets index are needed (about 15 MB).
"""
import requests

import config as C


def main():
    C.RAW.mkdir(parents=True, exist_ok=True)
    for f in C.HF_FILES:
        dst = C.RAW / f
        if dst.exists() and dst.stat().st_size > 0:
            print(f"exists  {f}")
            continue
        url = f"https://huggingface.co/datasets/{C.HF_DATASET}/resolve/main/{f}"
        r = requests.get(url, timeout=120, headers={"User-Agent": C.USER_AGENT})
        r.raise_for_status()
        dst.write_bytes(r.content)
        print(f"fetched {f} ({len(r.content):,} bytes)")


if __name__ == "__main__":
    main()
