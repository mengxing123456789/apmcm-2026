"""CLI: locate the repository and run solutions/A/check_reproduction.py."""
from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys
from typing import Optional


def find_repo(start: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Find a directory containing solutions/A/check_reproduction.py."""
    p = (start or pathlib.Path.cwd()).resolve()
    for cand in [p, *p.parents]:
        if (cand / "solutions" / "A" / "check_reproduction.py").exists():
            return cand
    env = os.environ.get("APMCM_REPO")
    if env and (pathlib.Path(env) / "solutions" / "A" / "check_reproduction.py").exists():
        return pathlib.Path(env)
    raise SystemExit("APMCM repository not found. Run inside the repo or set APMCM_REPO.")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="apmcm-check", description=__doc__)
    ap.add_argument("--repo", type=pathlib.Path, default=None, help="repository root")
    ap.add_argument("--python", default=sys.executable, help="Python used for the checker")
    ap.add_argument("--version", action="version", version="apmcm-toolkit 1.0.0")
    ns, rest = ap.parse_known_args(argv)
    root = find_repo(ns.repo) if ns.repo is None else ns.repo.resolve()
    target = root / "solutions" / "A" / "check_reproduction.py"
    if not target.exists():
        raise SystemExit(f"missing {target}")
    cmd = [ns.python, str(target), *rest]
    print("running:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(target.parent))


if __name__ == "__main__":
    raise SystemExit(main())
