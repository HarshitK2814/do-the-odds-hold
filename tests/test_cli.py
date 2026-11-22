import subprocess
import sys


def test_quick_runs():
    r = subprocess.run([sys.executable, "-m", "odds.cli", "quick"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    assert "QUICK OK" in r.stdout
