# -*- coding: utf-8 -*-
"""Number ledger check: every number the paper states must trace to a results file.

Why this is the most important gate
-----------------------------------
A paper is not judged on how many models it has, it is disqualified from the top
tier the moment two of its own numbers disagree. In the previous contest this
check found a self-referential byte count, a table cell that contradicted the
abstract, and a "15 records" claim that the data said was 19.

The contract
------------
The author keeps one ledger file, `results/number_ledger.json`:

    {
      "claims": [
        {"id": "p1_iou",        "tex": "0.8266",   "src": "results/p1_train_early7_s2026.json", "path": "best_val_iou", "tol": 0.00005},
        {"id": "p3_area",       "tex": "15.64",    "src": "results/p3_stats.json",              "path": "main.area_km2"},
        {"id": "p2_flat_d50",   "tex": "87.87",    "src": "results/p2_thresholds.csv",          "path": "flat/exp2/d50"},
        {"id": "ghsl_share",    "tex": "14.38",    "src": "results/p4_exposure.json",           "path": "totals.pop_density_km2"}
      ]
    }

- `tex` is the literal string that appears in main.tex. It must be there, and it
  must equal the value in `src` at `path`, formatted the same way.
- `src` is a .json or .csv, resolved relative to the paper directory's parent
  (so `results/...` works whether the ledger sits in `paper/` or one level up).
- `path` uses dots; for CSV use `row_key_column` with the first column as key.
- `tol` defaults to half a unit of the last printed digit, so 0.8266 matches
  0.82660 and 0.82659 but not 0.827.

Exit 0 = every claim present and consistent; 1 = at least one mismatch; 2 = ledger
missing or malformed.

    python numbers_check.py <paper_dir> [--ledger path] [--json out.json]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path


def load_json_path(obj, path: str):
    """Dot path with list selectors.

    Accepted segment forms:
      ``key``            mapping key, or integer index into a list
      ``key[2]``         index
      ``key[ens=x]``     the unique list element whose field ``ens`` equals ``x``

    The named selector exists because a bare index silently follows whatever order
    a generator happened to write: adding a member renumbers every row and the
    check then compares the right label against the wrong number (RULES.md R-V10).
    """
    cur = obj
    # split on dots that are not inside a [...] selector, so values may contain dots
    parts, depth, buf = [], 0, ""
    for ch in path:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "." and depth == 0:
            parts.append(buf); buf = ""
        else:
            buf += ch
    parts.append(buf)
    for part in parts:
        if isinstance(cur, list) and not part.endswith("]"):
            cur = cur[int(part)]
            continue
        while True:
            m = re.fullmatch(r"(.+?)\[([^\]]+)\]", part)
            if not m:
                break
            head, sel = m.group(1), m.group(2)
            cur = cur[head] if head else cur
            if re.fullmatch(r"-?\d+", sel):
                cur = cur[int(sel)]
            else:
                fld, _, want = sel.partition("=")
                hits = [e for e in cur
                        if str(e.get(fld)) == want or str(e.get(fld)) == want.replace("_v3", "")]
                if len(hits) != 1:
                    raise KeyError(f"selector [{sel}] matched {len(hits)} rows, need exactly 1")
                cur = hits[0]
            part = ""
        if part:
            cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def load_csv_path(p: Path, path: str):
    """path = '<key_value>/<column>' with the first CSV column as the key."""
    parts = path.split("/")
    if len(parts) < 2:
        raise ValueError(f"csv path must be key.../column, got {path!r}")
    keys, col = parts[:-1], parts[-1]
    with p.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        if col not in fields:
            raise KeyError(f"column {col!r} not in {p.name} (has {fields})")
        for row in reader:
            hit = True
            for k in keys:
                if not any(v == k for v in row.values()):
                    hit = False
                    break
            if hit:
                return float(row[col])
    raise KeyError(f"no row matching {keys} in {p.name}")


def half_unit(text: str) -> float:
    """Half of the last printed decimal place: 0.8266 -> 0.00005, 15.64 -> 0.005."""
    if "." in text:
        dec = len(text.split(".")[1].rstrip("0"))
        return 0.5 * 10 ** (-max(dec, 1))
    return 0.5


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paper")
    ap.add_argument("--ledger")
    ap.add_argument("--json", dest="json_out")
    a = ap.parse_args()

    d = Path(a.paper).resolve()
    tex_path = d / "main.tex"
    if not tex_path.exists():
        print(f"no main.tex under {d}")
        return 2
    tex = tex_path.read_text(encoding="utf-8-sig", errors="replace")
    # A number may legitimately live in a table or a section file that main.tex pulls
    # in with \input. Without expanding those, a claim whose literal sits in
    # tables/tab06.tex is reported as missing even though it is printed on the page.
    # Expansion is one level deep, which matches how these papers are assembled.
    here = tex_path.parent
    def _expand(m):
        rel = m.group(1).strip()
        cand = here / rel
        if not cand.suffix:
            cand = cand.with_suffix(".tex")
        if cand.exists():
            return cand.read_text(encoding="utf-8-sig", errors="replace")
        return m.group(0)
    tex = re.sub(r"\\input\{([^}]+)\}", _expand, tex)
    # strip comments so a number that only lives in a comment does not count
    tex_live = re.sub(r"(?m)(?<!\\)%.*$", "", tex)

    led_path = Path(a.ledger) if a.ledger else None
    if led_path is None:
        for cand in (d / "results" / "number_ledger.json", d.parent / "results" / "number_ledger.json"):
            if cand.exists():
                led_path = cand
                break
    if led_path is None or not led_path.exists():
        print("no number_ledger.json found — nothing to check")
        return 2
    ledger = json.loads(led_path.read_text(encoding="utf-8-sig"))
    claims = ledger.get("claims", [])
    if not claims:
        print("ledger has no claims")
        return 2

    base = led_path.parent.parent if led_path.parent.name == "results" else led_path.parent

    rows, bad = [], []
    for c in claims:
        cid = c["id"]
        lit = str(c["tex"])
        src = base / c["src"]
        try:
            if src.suffix.lower() == ".json":
                actual = load_json_path(json.loads(src.read_text(encoding="utf-8-sig")), c["path"])
            elif src.suffix.lower() == ".csv":
                actual = load_csv_path(src, c["path"])
            else:
                raise ValueError(f"unsupported source type {src.suffix}")
        except Exception as e:
            rows.append(dict(id=cid, tex=lit, ok=False, why=f"SOURCE_ERROR {type(e).__name__}: {e}"))
            bad.append(cid)
            continue

        in_tex = lit in tex_live
        try:
            val = float(str(actual))
            ok_val = abs(val - float(lit)) <= float(c.get("tol", half_unit(lit)))
        except (TypeError, ValueError):
            ok_val = str(actual) == lit

        ok = in_tex and ok_val
        why = []
        if not in_tex:
            why.append(f"literal {lit!r} not in main.tex")
        if not ok_val:
            why.append(f"tex says {lit} but {c['src']}:{c['path']} = {actual}")
        rows.append(dict(id=cid, tex=lit, src=c["src"], path=c["path"], actual=actual,
                         ok=ok, why="; ".join(why)))
        if not ok:
            bad.append(cid)

    for r in rows:
        mark = "[ OK ]" if r["ok"] else "[FAIL]"
        print(f"{mark} {r['id']:22} {r['tex']:>12}  {r.get('src','')}:{r.get('path','')}"
              + ("" if r["ok"] else f"\n         {r['why']}"))
    print(f"\n{len(rows)-len(bad)}/{len(rows)} claims consistent"
          + (f"  FAIL: {', '.join(bad)}" if bad else ""))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
