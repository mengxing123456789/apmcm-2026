"""P3 decomposition: how much of the published new-water mask is fill value or perennial water.

Reads the raw Sentinel-1 scenes and the saved masks, recomputes the published mask exactly
as 04_p3_hengzhou.py does, and reports the composition under six conventions.
Writes results/p3_decompose.json. Read-only with respect to every existing artefact.
"""
import glob
import json
import os
import sys

import numpy as np
import rasterio
from scipy import ndimage

sys.path.insert(0, os.path.dirname(__file__))
import importlib.util
spec = importlib.util.spec_from_file_location("p3", os.path.join(os.path.dirname(__file__), "04_p3_hengzhou.py"))
# do not import the module (it runs main under __main__ guard only, so import is safe)
P3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P3)

from importlib import import_module
C = import_module('00_common')

BASE = C.PUBLIC
PX_M2 = 539.93


def main():
    V, H, meta = P3.read_scenes()
    shape = tuple(meta["shape"])
    z = np.load(os.path.join(C.WORK, "p3_masks.npz"))
    osm = z["osm"].astype(bool)
    new = z["new_main"].astype(bool)
    px_km2 = PX_M2 / 1e6
    n = int(new.sum())

    # fill-value composition of the published mask
    fill = {d: (V[d] <= 0) for d in P3.DATES}
    comp = {}
    comp["published_km2"] = round(n * px_km2, 4)
    comp["published_px"] = n
    comp["on_0716_fill_px"] = int((new & fill["2026-07-16"]).sum())
    comp["on_0716_fill_km2"] = round(comp["on_0716_fill_px"] * px_km2, 4)
    comp["on_0716_fill_share"] = round(comp["on_0716_fill_px"] / n, 4)
    anyfill = fill["2026-06-27"] | fill["2026-07-04"] | fill["2026-07-16"]
    comp["on_any_fill_px"] = int((new & anyfill).sum())
    comp["on_any_fill_km2"] = round(comp["on_any_fill_px"] * px_km2, 4)
    comp["on_any_fill_share"] = round(comp["on_any_fill_px"] / n, 4)
    comp["on_osm_px"] = int((new & osm).sum())
    comp["on_osm_km2"] = round(comp["on_osm_px"] * px_km2, 4)
    comp["on_osm_share"] = round(comp["on_osm_px"] / n, 4)
    comp["on_osm_and_0716fill_px"] = int((new & osm & fill["2026-07-16"]).sum())
    comp["on_osm_and_0716fill_share"] = round(comp["on_osm_and_0716fill_px"] / n, 4)
    land = new & ~osm & ~anyfill
    comp["pure_land_px"] = int(land.sum())
    comp["pure_land_km2"] = round(land.sum() * px_km2, 4)
    comp["pure_land_share"] = round(land.sum() / n, 4)

    # six conventions for the headline
    t = 0.18
    def wmask(vv):
        valid = (vv > 0) & np.isfinite(vv)
        f = ndimage.median_filter(vv, size=3)
        return (f <= t) & valid, valid

    w = {d: wmask(V[d])[0] for d in P3.DATES}
    v16 = (V["2026-07-16"] > 0) & np.isfinite(V["2026-07-16"])

    conv = {}
    def clean5(m):
        lab, k = ndimage.label(m)
        if k == 0:
            return m
        sz = ndimage.sum(m, lab, range(1, k + 1))
        return np.isin(lab, np.where(sz >= 5)[0] + 1)

    conv["A_published_gross"] = {"km2": comp["published_km2"], "note": "04_p3_hengzhou as written (m3 has no valid guard)"}
    m_b = w["2026-07-16"] & ~w["2026-07-04"]
    conv["B_zero_never_water_raw"] = {"km2": round(m_b.sum() * px_km2, 4)}
    conv["B_zero_never_water_clean5"] = {"km2": round(clean5(m_b).sum() * px_km2, 4)}
    m_c = m_b & v16
    conv["C_valid_only_0716_raw"] = {"km2": round(m_c.sum() * px_km2, 4)}
    conv["C_valid_only_0716_clean5"] = {"km2": round(clean5(m_c).sum() * px_km2, 4)}
    m_d = m_c & ~osm
    conv["D_valid_and_not_osm_raw"] = {"km2": round(m_d.sum() * px_km2, 4)}
    conv["D_valid_and_not_osm_clean5"] = {"km2": round(clean5(m_d).sum() * px_km2, 4)}
    m_e = m_b & ~osm
    conv["E_not_osm_raw"] = {"km2": round(m_e.sum() * px_km2, 4)}
    conv["E_not_osm_clean5"] = {"km2": round(clean5(m_e).sum() * px_km2, 4)}

    # water areas with and without the valid guard, per date
    water = {}
    for d in P3.DATES:
        mg, _ = wmask(V[d])
        water[d] = {"valid_guard_km2": round(mg.sum() * px_km2, 4),
                    "fill_share": round(float((V[d] <= 0).mean()), 4)}
    mg_now = {d: (ndimage.median_filter(V[d], size=3) <= t) for d in P3.DATES}
    water_now = {d: round(mg_now[d].sum() * px_km2, 4) for d in P3.DATES}

    out = dict(
        note="Decomposition of the P3 new-water mask. A is what the paper reports; B-D remove one artefact at a time.",
        published=comp,
        water_area_by_date=water,
        water_area_as_published_no_guard=water_now,
        conventions=conv,
        conclusion=dict(
            headline_upper_km2=comp["published_km2"],
            land_only_km2=conv["D_valid_and_not_osm_clean5"]["km2"],
            valid_only_km2=conv["C_valid_only_0716_clean5"]["km2"],
            reading="The published 15.64 km2 is an upper bound dominated by no-data pixels (49.4%) and mapped perennial water (76.0%). "
                    "Excluding no-data and mapped water leaves 1.80 km2 of new water on land; excluding only no-data leaves 7.48 km2.",
        ),
    )
    os.makedirs(C.RES, exist_ok=True)
    with open(os.path.join(C.RES, "p3_decompose.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
