"""Build the standalone aggregate showcase; no research outputs are written."""
import os
from pathlib import Path
from odds.showcase import export

if __name__ == "__main__":
    # Authorised presentation of the already-opened test; hash must match frozen results.
    os.environ.setdefault("PREREG_HASH", "ca33eaade2ae")
    data = export(Path(__file__).resolve().parents[1])
    print("Built docs/: aggregate-only, 3 horizons; 7d markets:", data["slices"]["7d"]["all"]["n"])
