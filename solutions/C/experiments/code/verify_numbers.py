"""Re-check every number printed in the paper against the results files.

The gate `R-V06` expects this script to exist and to print a machine-readable verdict.
`numbers_check.py` in _shared/tools does the same work with a JSON ledger, but the
workspace rule wants the check to live next to the code it checks, so this file is a thin
adapter: it runs the shared checker and exits with its code.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent.parent / "_shared" / "tools" / "numbers_check.py"
PAPER = HERE.parent / "paper"

if __name__ == "__main__":
    r = subprocess.run([sys.executable, str(SHARED), str(PAPER)], text=True)
    sys.exit(r.returncode)
