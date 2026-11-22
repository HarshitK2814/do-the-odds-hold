"""H1/H2 + exploratory on the frozen panel. Needs PREREG_HASH set (see research/experiment_log.md)."""
import json
import sys
from pathlib import Path

from odds.confirm import run_milestone_a

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    n_boot = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    h = run_milestone_a(ROOT, n_boot=n_boot)
    print(json.dumps({k: h[k] for k in ["h1", "h2", "test_7d_murphy"]}, indent=2, default=float))
