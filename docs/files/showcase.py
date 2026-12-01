"""Aggregate-only presentation export; frozen hypothesis results are never recomputed."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import yaml
from qcore.splits import Splits, file_hash

from odds.calib import bootstrap_bin_freq, reliability_table
from odds.confirm import load_period

EDGES = np.linspace(0, 1, 21)
SEED = 20261125


def aggregate(df, n_boot=1000):
    """Twenty fixed bins, resampling whole events within the selected sample."""
    table = reliability_table(df.p, df.y, EDGES)
    if len(df):
        draws = bootstrap_bin_freq(df.p, df.y, df.event_ticker, EDGES, n_boot, SEED)
    else:
        draws = np.full((n_boot, 20), np.nan)
    bins = []
    for i, row in table.iterrows():
        finite = draws[:, i][np.isfinite(draws[:, i])]
        lo, hi = np.quantile(finite, [0.025, 0.975]) if len(finite) else (None, None)
        sub = df[(df.p >= row.bin_lo) & (df.p < row.bin_hi if i < 19 else df.p <= row.bin_hi)]
        bins.append({"lo": float(row.bin_lo), "hi": float(row.bin_hi), "n": int(row.n),
                     "events": int(sub.event_ticker.nunique()),
                     "price": float(row.mean_price) if row.n else None,
                     "freq": float(row.freq) if row.n else None,
                     "ci95": [float(lo), float(hi)] if len(finite) else None,
                     "valid_draws": int(len(finite))})
    return {"n": len(df), "events": int(df.event_ticker.nunique()), "bins": bins}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export(root: Path, n_boot=1000):
    root = Path(root)
    prereg = root / "research/preregistration.md"
    headline = json.loads((root / "results/milestone_a/headline.json").read_text())
    if headline["prereg_hash"] != file_hash(prereg):
        raise ValueError("Frozen pre-registration hash differs from headline")
    splits = Splits.from_dict(yaml.safe_load((root / "configs/splits.yaml").read_text()))
    if list(splits.test) != headline["splits"]["test"]:
        raise ValueError("Test window differs from frozen result")
    panel = pl.read_parquet(root / "data/panel.parquet")
    samples = {h: load_period(panel, splits, "test", prereg, horizon=h) for h in ("1d", "7d", "30d")}
    primary = samples["7d"]
    if len(primary) != headline["h1"]["n_markets"] or primary.event_ticker.nunique() != headline["h1"]["n_events"]:
        raise ValueError("Panel counts differ from frozen headline")
    for df in samples.values():
        if not ((df.last_time <= df.t_h) & (df.last_time >= df.t_h - pd.Timedelta(hours=48)) & (df.open_time <= df.t_h)).all():
            raise ValueError("Invalid point-in-time observation")
    data = {"schema_version": 1, "venue": "Kalshi", "test": list(splits.test), "headline": headline,
            "provenance": {"panel_sha256": sha256(root / "data/panel.parquet"),
                           "prereg_sha256": sha256(prereg), "headline_sha256": sha256(root / "results/milestone_a/headline.json"),
                           "bootstrap": "event_ticker clusters; pointwise percentile intervals; not simultaneous or multiplicity-adjusted",
                           "n_boot": n_boot, "seed": SEED, "bin_edges": EDGES.tolist(),
                           "price_rule": "Last YES trade at or before actual close_time minus horizon, at most 48h old; market open at horizon"},
            "categories": ["all"] + sorted(set(primary.category)), "slices": {}}
    for horizon, df in samples.items():
        data["slices"][horizon] = {cat: aggregate(df if cat == "all" else df[df.category == cat], n_boot)
                                   for cat in data["categories"]}
    docs = root / "docs"
    (docs / "kit").mkdir(parents=True, exist_ok=True)
    (docs / "files").mkdir(exist_ok=True)
    for name in ("kit.css", "kit.js"):
        shutil.copy2(root.parent / "site-kit" / name, docs / "kit" / name)
    for rel in ("research/preregistration.md", "research/results_milestone_a.md", "research/experiment_log.md", "pdf/milestone_a.pdf"):
        shutil.copy2(root / rel, docs / "files" / Path(rel).name)
    # Source excerpts are downloadable without exposing market-level data or the raw archive.
    for rel in ("src/odds/panel.py", "src/odds/calib.py", "src/odds/showcase.py", "scripts/build_showcase.py"):
        shutil.copy2(root / rel, docs / "files" / Path(rel).name)
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
    (docs / "showcase.json").write_text(payload + "\n", encoding="utf-8")
    h1, h2 = headline["h1"], headline["h2"]
    replacements = {"@@DATA@@": payload.replace("</", "<\\/"), "@@SLOPE@@": f'{h1["slope"]:.2f}',
                    "@@SLOPE_CI@@": f'{h1["slope_ci95"][0]:.2f}–{h1["slope_ci95"][1]:.2f}',
                    "@@H1P@@": f'{h1["p"]:.4f}', "@@GAP@@": f'{h2["gap"]*100:+.2f}',
                    "@@GAP_CI@@": f'{h2["gap_ci95"][0]*100:+.2f} to {h2["gap_ci95"][1]*100:+.2f}',
                    "@@H2P@@": f'{h2["p"]:.3f}', "@@N@@": f'{h1["n_markets"]:,}', "@@EVENTS@@": f'{h1["n_events"]:,}',
                    "@@LONG_N@@": f'{h2["n_markets"]:,}', "@@LONG_EVENTS@@": str(h2["n_events"])}
    rows = []
    for b in data["slices"]["7d"]["all"]["bins"]:
        ci = b["ci95"]
        rows.append(f'<tr><td>{b["lo"]:.0%}–{b["hi"]:.0%}</td><td>{b["n"]:,}</td><td>{b["events"]:,}</td><td>{b["price"]:.1%}</td><td>{b["freq"]:.1%}</td><td>{ci[0]:.1%}–{ci[1]:.1%}</td></tr>' if b["n"] else f'<tr><td>{b["lo"]:.0%}–{b["hi"]:.0%}</td><td>0</td><td>0</td><td>—</td><td>—</td><td>—</td></tr>')
    replacements["@@ROWS@@"] = "".join(rows)
    # A real, dependency-free graphic remains visible with JavaScript disabled.
    dots = ''.join(f'<path d="M{80+640*b["price"]:.2f},{350-290*b["ci95"][0]:.2f}V{350-290*b["ci95"][1]:.2f}" stroke="currentColor" opacity=".6"/><circle cx="{80+640*b["price"]:.2f}" cy="{350-290*b["freq"]:.2f}" r="5" fill="currentColor"/>' for b in data['slices']['7d']['all']['bins'] if b['n'])
    replacements["@@FALLBACK@@"] = f'<svg viewBox="0 0 800 430" role="img" aria-label="7-day observed calibration: mean price versus YES frequency"><path d="M80 60V350H720 M80 350L720 60" fill="none" stroke="currentColor" stroke-dasharray="4 5" opacity=".5"/>{dots}<g fill="currentColor" font-size="16"><text x="310" y="405">Mean market price →</text><text x="80" y="30">Observed YES frequency</text><text x="66" y="375">0%</text><text x="690" y="375">100%</text></g></svg>'
    template = (root / "scripts/showcase.html").read_text(encoding="utf-8")
    for key, value in replacements.items():
        template = template.replace(key, value)
    (docs / "index.html").write_text(template, encoding="utf-8")
    (docs / ".nojekyll").touch()
    return data
