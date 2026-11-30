# Reproduction audit — what breaks when the supporting zip is the only input

The audit started from `Aapmcm00000000fj.zip` alone, extracted into an empty folder, with
the official attachments linked read-only under `data/`. Every claim below was observed by
running the scripts, not by reading them.

**Current package (2026-11-29):** about 2.4 MB (debug/QA scratch files excluded); **13 figures** and **23 table floats**
(17 shipped `tables/*.tex` files; three files each hold two floats); 118/118 numeric claims verified.

## 1. What the submitted zip contained

The first extraction (2026-11-27) had 178 entries / 4,229,787 B uncompressed: `code/` (52 `.py`), `results/` (81 JSON/CSV in the shipped package; the first extraction had 113 files),
`figures/` (12 PDF at first extraction; the final package carries 13, including `fig00_task_chain.pdf`), one `README.md`. No data, no cache, no trained weights, no
environment file, no data manifest, no entry point.

## 2. Defects found, in the order they stopped the run

| # | Symptom | Root cause | Fix now in the package |
|---|---|---|---|
| 1 | nothing ran outside the author's machine | `code/00_common.py:6` hard-coded `ROOT` to the author's working directory and created it on import | `ROOT` derived from `__file__`; every path relative |
| 2 | 18 scripts still wrote to `E:\...` | absolute `BASE` / `GHSL` / `OSM` / `SCENE_DIR` literals | all derive from `C.PUBLIC` / `C.AUX`; `APMCM_DATA`, `APMCM_PUBLIC`, `APMCM_AUX`, `APMCM_DEM` override them |
| 3 | `00b_audit.py` died on `work/cache/sar.npy` | the cache builder was never packaged | `code/00a_build_cache.py` added (3,000 GeoTIFFs → four `.npy` arrays) |
| 4 | `03_p2_grading.py` died on `work/dem_mosaic_3as.tif` | the DEM mosaics were built ad hoc and never scripted | `code/00c_build_dem.py` added; `code/00e_fetch_dem.py` downloads the ten missing public training tiles into `data/aux/dem_tiles` |
| 4b | `05_p4_exposure.py` died on `work/pop_window.npz` | the population-window extractor was never packaged | `code/00d_build_pop.py` added (WorldPop window on the S1 bounding box) |
| 4c | the ensemble found 0 members | training wrote checkpoints but never the probability maps | `reproduce.ps1` now runs `02_p1_eval.py --tag ... --variant ...` after every member, and trains all fifteen members (nine v1, six v3) |
| 5 | 12 figures could not be drawn | `figstyle.py` lived in `_shared/tools`, outside the zip | copied to `code/figstyle.py`; the three figure scripts import from `code/` |
| 6 | `11_numbers.py` died with `FileNotFoundError` | it writes `paper/numbers.tex`, but `paper/` was not in the zip | `paper/` (main.tex, class, numbers.tex, AI section) shipped |
| 7 | `12_ledger.py` patched a non-existent paper and imported a missing checker | second hard-coded `ROOT`, `SHARED` pointing at `_shared/tools` | both relative; `tools/numbers_check.py` shipped |
| 8 | `README.md` claimed environment variables that did not exist | the text was aspirational | rewritten with the real variables, the five data folders, and the four-step check |

## 3. What reproduces, and what cannot

Measured in a clean folder (`_repro/zip_test`) holding only the extracted zip plus the
official attachments:

| Stage | Result |
|---|---|
| `verify_inputs.py --strict` | PASS — five folders, file counts and byte totals all match the manifest |
| `00a_build_cache.py` | 1000/1000 patches, `sar (1000,256,256)`, `opt (1000,4,256,256)`, `label (1000,256,256)` |
| `00b_audit.py` | OK |
| `10_tables.py` | generates the main-text and appendix data tables; the remaining ones come from dedicated table scripts, and all 17 shipped table files in `expected_tables.sha256` are byte-identical, giving the 23 table floats printed in the paper (three files each hold two floats) |
| `11_numbers.py` | 355 macros defined (225 referenced) |
| `12_ledger.py` | 118 claims |
| `verify_numbers.py` | 118/118 claims consistent |
| `check_reproduction.py` | verdict PASS (0 table mismatches, numbers OK) |
| `03_p2_grading.py` and later | OK after the fifteen members were trained; the retrained six-member ensemble gives aggregate IoU 0.8447 and Brier 0.01804 against 0.8413 and 0.01863 in the submitted run (a single retrain; differences come from GPU non-determinism and early-stopping epoch selection, not from a seed distribution). P2 grading gives DP cost 156,699.5 against 184,863.0 (−15.2%) and grade area 126.00 against 122.43 km² (+2.9%) on the same single retrain. These P1/P2 differences are reported as single-retrain differences; they are not presented as statistical fluctuation. P3–P5 key results and all their tables are byte-identical. |

Three classes of input sit outside the zip:

1. **Official attachments** — labels, SAR, optical, public data. Required, free, and
   listed in `data_manifest.json`.
2. **Public third-party layers** — Copernicus DEM (the hengzhou tiles are in the official
   public folder; the ten training tiles are not), OSM extract, GHSL built-up raster.
   All free, none in the attachment set.
3. **Model weights** — fifteen checkpoints of 18–22 MB (nine v1, six v3). They exceed the 20 MB cap for
   the entire archive, so they are not included. `.\reproduce.ps1 -Full` retrains them
   from the fixed seeds on one GPU in about 1.1 hours; everything downstream then reruns.

## 4. What this means for the paper

The tables, numbers and figures in the paper are reproducible from the shipped `results/`
without a GPU. The full pixel-to-map chain is reproducible only after retraining. This is
stated in the README rather than hidden, because a reader who unzips the package and finds
`FileNotFoundError` on the first script trusts nothing else in it.

## 5. Residual risk found during the audit

- Rebuilding the hengzhou DEM from the official 1-arc-second tiles gives a mosaic whose
  mean absolute difference from the submitted mosaic is 2.2 m (max 47 m, 26% of cells
  identical), because the submitted mosaic used a different resampling pass. Slope-based
  filters use a 15-degree cut, so this is unlikely to move a site, but the submitted
  mosaic should be treated as the reference surface.
- `figstyle` and `numbers_check` were living outside the package. Any future change to
  them silently changes the figures or the verification, so they are now copied inside
  and versioned with the code.

## 6. Numeric provenance (final check, 2026-11-29)

- `numbers_check.py` with `results/number_ledger.json`: **118/118 claims consistent**, 0 missing and 0 mismatched.
- `check_reproduction.py` on a clean extraction of the final zip: **tables 17/17 byte-identical**, **numbers 118/118**, `verdict: PASS`.
- `figures/`: 13 PDFs. Eleven are data figures generated by `code/07_figures.py`, `code/09_figures_p1p2.py` and `code/50_make_task_chain.py`; `fig02_pipeline.pdf` is the architecture schematic and `fig00_task_chain.pdf` is the task-chain schematic, both explicitly labelled as dependencies rather than measurements.
- Placeholder scan over `paper/`, `tables/` and `code/`: no `TODO`, `FIXME`, `placeholder`, `dummy` or `fabricat*` tokens. Every `\includegraphics` target exists.
- The paper states 13 figures and 23 table floats; the compiled PDF and the manuscript give the same counts.
