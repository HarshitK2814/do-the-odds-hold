"""Frozen raw-data snapshot: pinned Hugging Face revision + sha256 manifest.

Vendors revise history (P7 lesson), so analysis code only ever reads files whose hashes match
snapshot/MANIFEST.json.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO_ID = "TrevorJS/kalshi-trades"
REVISION = "5c622baffd0c8eeac8001ba05525803f544e4953"
FILES = [f"markets-{i:04d}.parquet" for i in range(4)] + [f"trades-{i:04d}.parquet" for i in range(16)]


class SnapshotMismatch(RuntimeError):
    pass


def sha256_file(path: str | Path, chunk: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def write_manifest(files: list[Path], manifest: Path, meta: dict) -> dict:
    out = dict(meta)
    out["files"] = [{"name": Path(f).name, "bytes": Path(f).stat().st_size, "sha256": sha256_file(f)} for f in files]
    Path(manifest).write_text(json.dumps(out, indent=2) + "\n")
    return out


def verify_snapshot(manifest: Path, raw_dir: Path) -> None:
    spec = json.loads(Path(manifest).read_text())
    for f in spec["files"]:
        p = Path(raw_dir) / f["name"]
        if not p.exists():
            raise SnapshotMismatch(f"{f['name']} missing from {raw_dir}")
        if p.stat().st_size != f["bytes"] or sha256_file(p) != f["sha256"]:
            raise SnapshotMismatch(f"{f['name']} does not match the frozen snapshot")


def fetch_snapshot(raw_dir: Path, manifest: Path) -> dict:
    from huggingface_hub import hf_hub_download

    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in FILES:
        paths.append(Path(hf_hub_download(REPO_ID, name, repo_type="dataset", revision=REVISION, local_dir=raw_dir)))
        print("got", name, flush=True)
    meta = {
        "source": f"https://huggingface.co/datasets/{REPO_ID}",
        "revision": REVISION,
        "licence": "CC-BY-4.0",
        "origin": "Kalshi public market-data API (trades endpoint; market metadata backfilled)",
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return write_manifest(paths, manifest, meta)
