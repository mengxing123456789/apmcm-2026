"""Verify that the inputs this package expects are present and unmodified.

The manifest stores, for each input root, the number of files, the total byte
count and a tree hash over the sorted (relative path, size) list.  The tree hash
does not read file contents, so it is fast enough for the 3,000 GeoTIFFs of the
official attachments while still catching a truncated download, a renamed file
or a missing block.

Usage:
    python verify_inputs.py [--data DIR] [--strict]

Exit codes: 0 all present and matching, 1 mismatch, 2 missing directory.
"""
import argparse
import hashlib
import json
import os
import sys


def tree_hash(root, skip_dirs=()):
    entries = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            entries.append((rel, os.path.getsize(full)))
    entries.sort()
    h = hashlib.sha256()
    for rel, size in entries:
        h.update(f"{rel}:{size}\n".encode())
    return len(entries), sum(s for _, s in entries), h.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("APMCM_DATA", os.path.join(here, "data")))
    ap.add_argument("--strict", action="store_true", help="treat a hash mismatch as failure")
    args = ap.parse_args()

    with open(os.path.join(here, "data_manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)

    folder = {"labels": "label information", "sar": "post-disaster SAR images",
              "optical": "pre-disaster optical images", "public": "public", "aux": "aux"}
    missing = 0
    bad = 0
    for key, want in manifest.items():
        root = os.path.join(args.data, folder.get(key, key))
        if not os.path.isdir(root):
            print(f"[MISS] {key:9s} {root}")
            missing += 1
            continue
        skip = ("dem_tiles",) if key == "aux" else ()
        n, total, digest = tree_hash(root, skip)
        ok_n = n == want["n_files"]
        ok_b = total == want["total_bytes"]
        ok_h = digest == want["tree_sha256"]
        flag = "OK  " if (ok_n and ok_b and ok_h) else "DIFF"
        print(f"[{flag}] {key:9s} files {n}/{want['n_files']}  bytes {total:,}/{want['total_bytes']:,}")
        if not (ok_n and ok_b):
            missing += 1
        if not ok_h and args.strict:
            bad += 1
            print(f"        tree hash {digest} != {want['tree_sha256']}")

    print(f"\nverdict: {'PASS' if missing == 0 and bad == 0 else 'FAIL'} "
          f"(missing={missing}, hash_mismatch={bad})")
    return 0 if missing == 0 and bad == 0 else (2 if missing else 1)


if __name__ == "__main__":
    sys.exit(main())
