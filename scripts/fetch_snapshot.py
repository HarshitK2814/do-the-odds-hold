"""Download the pinned Kalshi mirror into data/raw/ and write snapshot/MANIFEST.json (~5.7 GB, ~6 min)."""
from pathlib import Path

from odds.data import fetch_snapshot

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    out = fetch_snapshot(ROOT / "data" / "raw", ROOT / "snapshot" / "MANIFEST.json")
    print(len(out["files"]), "files,", round(sum(f["bytes"] for f in out["files"]) / 1e9, 2), "GB")
