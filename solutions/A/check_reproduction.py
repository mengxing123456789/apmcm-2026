"""Check a reproduction run against the shipped expected artefacts.

Two checks, both cheap:

1. Every table in expected_tables.sha256 is compared byte-for-byte after
   normalising CRLF to LF.  A table that differs means a downstream number moved
   and the paper no longer matches the code.
2. code/verify_numbers.py is run; it re-reads every number printed in
   paper/main.tex against results/*.json and prints "N/N claims consistent".

Usage: python check_reproduction.py
Exit: 0 both checks pass, 1 a table moved, 2 the number audit failed.
"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def norm_hash(path):
    data = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def main():
    expected = {}
    with open(os.path.join(HERE, "expected_tables.sha256"), encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            digest, name = line.split(None, 1)
            expected[name.strip()] = digest

    bad = 0
    for name, digest in sorted(expected.items()):
        path = os.path.join(HERE, "tables", name)
        if not os.path.exists(path):
            print(f"[MISS] {name}")
            bad += 1
            continue
        got = norm_hash(path)
        if got != digest:
            print(f"[DIFF] {name}  {got[:12]} != {digest[:12]}")
            bad += 1
        else:
            print(f"[ OK ] {name}")
    print(f"tables: {len(expected) - bad}/{len(expected)} identical")

    r = subprocess.run([sys.executable, os.path.join(HERE, "code", "verify_numbers.py")],
                       cwd=HERE, text=True, capture_output=True)
    tail = (r.stdout or "").strip().splitlines()[-1:] or [""]
    print(f"numbers: {tail[0]}")
    ok_numbers = "claims consistent" in tail[0] and "FAIL" not in (r.stdout or "")

    verdict = "PASS" if bad == 0 and ok_numbers else "FAIL"
    print(f"\nverdict: {verdict} (table_mismatch={bad}, numbers_ok={ok_numbers})")
    return 0 if verdict == "PASS" else (1 if bad else 2)


if __name__ == "__main__":
    sys.exit(main())
