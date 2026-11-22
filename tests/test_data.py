import json

import pytest

from odds.data import SnapshotMismatch, sha256_file, verify_snapshot, write_manifest


def test_sha256_known_value(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"abc")
    assert sha256_file(f) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_manifest_roundtrip_and_tamper(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "x.parquet").write_bytes(b"one")
    (raw / "y.parquet").write_bytes(b"two")
    man = tmp_path / "MANIFEST.json"
    out = write_manifest(sorted(raw.glob("*.parquet")), man, {"revision": "r1"})
    assert out["revision"] == "r1" and [f["name"] for f in out["files"]] == ["x.parquet", "y.parquet"]
    assert json.loads(man.read_text())["files"][0]["bytes"] == 3
    verify_snapshot(man, raw)  # no error
    (raw / "y.parquet").write_bytes(b"TWO")
    with pytest.raises(SnapshotMismatch, match="y.parquet"):
        verify_snapshot(man, raw)


def test_missing_file_detected(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "x.parquet").write_bytes(b"one")
    man = tmp_path / "MANIFEST.json"
    write_manifest([raw / "x.parquet"], man, {})
    (raw / "x.parquet").unlink()
    with pytest.raises(SnapshotMismatch, match="missing"):
        verify_snapshot(man, raw)
