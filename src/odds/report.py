"""Figure, plain-English result sentences, results markdown and the data file the Typst PDF reads."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import polars as pl
import yaml
from qcore.splits import Splits
from sklearn.isotonic import IsotonicRegression

from odds import calib
from odds.confirm import load_period

ACCENT = "#7c6fd6"  # print-safe violet (site accent #c4b5fd is too light on white paper)
INK = "#111111"


def fmt_p(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def h1_sentence(h: dict) -> str:
    lo, hi = h["slope_ci95"]
    a, b = h["intercept"], h["slope"]
    alo, ahi = h["intercept_ci95"]
    head = (f"Calibration slope {b:.2f} (95% CI {lo:.2f} to {hi:.2f}; {h['n_markets']:,} markets in "
            f"{h['n_events']:,} events; {fmt_p(h['p'])}); intercept {a:.2f} (95% CI {alo:.2f} to {ahi:.2f}). ")
    if b > 1:
        tail = ("A slope of 1 is perfect calibration; this slope means outcomes are more extreme than prices "
                "(the longshot pattern: cheap contracts too dear, dear ones too cheap).")
    else:
        tail = "A slope of 1 is perfect calibration."
        if a < 0 and b != 1:
            x = 1.0 / (1.0 + np.exp(-a / (1.0 - b)))
            tail += (f" The point estimates put the fitted curve below the diagonal for prices above about {x:.2f}: "
                     f"there, YES contracts resolved less often than their price. "
                     f"Below 15 cents there is no significant gap (H2).")
    return f"{head}{tail} H1: {h['verdict']}."


def h2_sentence(h: dict) -> str:
    lo, hi = h["gap_ci95"]
    s = (f"Contracts priced below 15 cents ({h['n_markets']:,} markets in {h['n_events']:,} events): mean price "
         f"{h['mean_price']:.3f}, realised frequency {h['freq']:.3f}, gap {h['gap']:+.3f} "
         f"(95% CI {lo:+.3f} to {hi:+.3f}; one-sided {fmt_p(h['p'])}). H2: {h['verdict']}.")
    if h["verdict"] == "not supported":
        s += " No evidence that cheap contracts are overpriced."
    return s


def _ci(v, lo, hi, fmt: str) -> str:
    return "n/a" if pd.isna(v) else f"{v:{fmt}} [{lo:{fmt}}, {hi:{fmt}}]"


def pdf_rows(expl: pd.DataFrame, head: dict) -> list[list[str]]:
    hz = {"1d": "1 day", "7d": "7 days", "30d": "30 days"}
    rows = []
    for _, r in expl[expl["period"] == "test"].iterrows():
        slope = _ci(r["slope"], r["slope_lo"], r["slope_hi"], ".2f")
        gap = _ci(r["gap"], r["gap_lo"], r["gap_hi"], "+.3f").replace("+", "")
        if r["slice_type"] == "all":
            name = f"All, {hz[r['horizon']]}"
            if r["horizon"] == "7d":
                name += " (pre-registered)"
                h1, h2 = head["h1"], head["h2"]
                slope = _ci(h1["slope"], *h1["slope_ci95"], ".2f")
                gap = _ci(h2["gap"], *h2["gap_ci95"], "+.3f").replace("+", "")
        else:
            name = f"{r['slice'].capitalize()} ({r['slice_type']}), 7 days"
        rows.append([name, f"{int(r['n_markets']):,}", f"{int(r['n_events']):,}", f"{r['brier']:.3f}", slope, gap])
    return rows


def exploratory_note(expl: pd.DataFrame) -> str:
    m = expl[(expl["period"] == "test") & (expl["horizon"] == "1d") & (expl["slice_type"] == "all")]
    if m.empty:
        return ""
    r = m.iloc[0]
    lo, hi, gap = r["gap_lo"], r["gap_hi"], r["gap"]
    if pd.isna(gap) or not (hi < 0 or lo > 0):
        return ""
    where = (f"Exploratory, not pre-registered: one day before close ({int(r['n_markets']):,} markets in "
             f"{int(r['n_events']):,} events), contracts priced below 15 cents resolved YES ")
    if gap < 0:
        body = f"{abs(gap):.3f} less often than their price (95% CI {abs(hi):.3f} to {abs(lo):.3f})"
    else:
        body = f"{abs(gap):.3f} more often than their price (95% CI {abs(lo):.3f} to {abs(hi):.3f})"
    return where + body + " — a hypothesis for the next stage, not a result. Chosen after seeing the table; one of about 20 uncorrected intervals; the 1-day and 7-day samples overlap."


def reliability_figure(df: pd.DataFrame, out_base: Path, n_boot: int = 1000, seed: int = 7) -> None:
    p, y, c = df["p"].to_numpy(float), df["y"].to_numpy(float), df["event_ticker"].to_numpy()
    edges = np.linspace(0, 1, 21)
    t = calib.reliability_table(p, y, edges)
    draws = calib.bootstrap_bin_freq(p, y, c, edges, n_boot, seed)
    lo, hi = np.nanquantile(draws, 0.025, axis=0), np.nanquantile(draws, 0.975, axis=0)
    ok = t["n"].to_numpy() > 0
    iso = IsotonicRegression(out_of_bounds="clip").fit(p, y)
    grid = np.linspace(0.01, 0.99, 99)
    fig, (ax, axh) = plt.subplots(2, 1, figsize=(6.4, 5.6), height_ratios=[4, 1], sharex=True,
                                  gridspec_kw={"hspace": 0.06})
    ax.plot([0, 1], [0, 1], color="#999999", lw=1, ls="--", label="perfect calibration")
    ax.plot(grid, iso.predict(grid), color=ACCENT, lw=1.6, label="isotonic fit")
    m = t["mean_price"].to_numpy()[ok]
    f = t["freq"].to_numpy()[ok]
    ax.errorbar(m, f, yerr=[f - lo[ok], hi[ok] - f], fmt="o", ms=3.5, color=INK, ecolor=INK, elinewidth=0.8,
                capsize=2, label="binned (95% CI, event-clustered)")
    ax.set_ylabel("Share that happened")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    axh.bar((edges[:-1] + edges[1:]) / 2, t["n"], width=0.045, color="#cccccc")
    axh.set_yscale("log")
    axh.set_ylim(bottom=1)
    axh.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axh.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: f"{v:g}" if v in (200, 400) else ""))
    axh.set_ylabel("Markets", fontsize=8)
    axh.set_xlabel("Price 7 days before close (last trade, dollars)")
    axh.spines[["top", "right"]].set_visible(False)
    for ext in ("png", "svg"):
        fig.savefig(f"{out_base}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def build(root: Path, repo_line: str) -> Path:
    root = Path(root)
    out = root / "results" / "milestone_a"
    head = json.loads((out / "headline.json").read_text())
    expl = pd.read_csv(out / "exploratory.csv")
    counts = json.loads((root / "results" / "panel_counts.json").read_text())
    man = json.loads((root / "snapshot" / "MANIFEST.json").read_text())
    sp = Splits.from_dict(yaml.safe_load((root / "configs" / "splits.yaml").read_text()))
    panel = pl.read_parquet(root / "data" / "panel.parquet")
    test = load_period(panel, sp, "test", root / "research" / "preregistration.md")
    reliability_figure(test, out / "fig_reliability_test_7d")
    mu = head["test_7d_murphy"]
    data = {
        "date": date.today().isoformat(), "prereg_hash": head["prereg_hash"], "revision": man["revision"][:12],
        "n_trades": f"{counts['n_trades']:,}", "n_eligible": f"{counts['markets']['eligible']:,}",
        "n_7d": f"{counts['horizons']['7d']['kept']:,}", "data_end": counts["data_end"][:10],
        "test_from": head["splits"]["test"][0], "test_to": head["splits"]["test"][1],
        "h1_sentence": h1_sentence(head["h1"]), "h2_sentence": h2_sentence(head["h2"]),
        "h1_verdict": head["h1"]["verdict"], "h2_verdict": head["h2"]["verdict"],
        "brier": f"{mu['brier']:.4f}", "rel": f"{mu['reliability']:.4f}", "res": f"{mu['resolution']:.4f}",
        "unc": f"{mu['uncertainty']:.4f}", "rows": pdf_rows(expl, head), "expl_note": exploratory_note(expl), "repo_line": repo_line,
        "excluded": {k: f"{v:,}" for k, v in counts["markets"].items() if isinstance(v, int)},
    }
    (out / "pdf_data.json").write_text(json.dumps(data, indent=2) + "\n")
    md = ["# Milestone A results (locked test, 7 days before close)", "",
          f"Pre-registration hash `{head['prereg_hash']}`. Test period {data['test_from']} to {data['test_to']}.", "",
          "## Confirmatory", "", f"- {data['h1_sentence']}", f"- {data['h2_sentence']}", "",
          f"Brier score {data['brier']} ≈ reliability {data['rel']} − resolution {data['res']} + uncertainty {data['unc']} (10-bin decomposition; the small remainder is within-bin variation).",
          "", "## Exploratory (no verdicts, no multiplicity correction)", "",
          *([data["expl_note"], ""] if data["expl_note"] else []),
          "| Slice | Markets | Events | Brier | Slope [95% CI] | Gap <15c [95% CI] |", "|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(r) + " |" for r in data["rows"]]
    md += ["", "Figure: `results/milestone_a/fig_reliability_test_7d.png`.", ""]
    (root / "research" / "results_milestone_a.md").write_text("\n".join(md), encoding="utf-8")
    import typst

    pdf = root / "pdf" / "milestone_a.pdf"
    typst.compile(str(root / "pdf" / "milestone_a.typ"), output=str(pdf), root=str(root))
    return pdf
