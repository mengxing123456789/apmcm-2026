# Data and trained weights (release assets)

The git repository does **not** contain the official GeoTIFFs or the 15 checkpoints.
They are attached to this release as three split ZIP volumes (total 2,941,495,525 B):

```
apmcm-2026-data-and-weights-v1.0.0.zip.001   1,468,006,400 B
apmcm-2026-data-and-weights-v1.0.0.zip.002   1,468,006,400 B
apmcm-2026-data-and-weights-v1.0.0.zip.003       5,482,725 B
DATA_SHA256SUMS.txt                          SHA-256 of the three parts
```

## What is inside

```
data/label information/           1000 label_*.tif
data/post-disaster SAR images/    1000 after_gf3_hh_*.TIF
data/pre-disaster optical images/ 1000 before_s2_*.TIF
data/public/                      10 official public rasters (DEM / WorldPop / GHSL / OSM / Browser_images)
data/aux/                         121 files: DEM tiles, GHSL, OSM, WorldPop windows
work/*.pt                         15 checkpoints: v1 nine (early7/dual_concat/dual_cross × 3 seeds)
                                  + v3 six (early7/dual_cross × 3 seeds)
```

`data/aux` includes the ten Copernicus DEM training tiles, so `00e_fetch_dem.py` is not
needed if you extract this archive.

## Extract

From the repository root:

```powershell
7z x release\v1.0.0\apmcm-2026-data-and-weights-v1.0.0.zip.001 -o solutions\A
```

7-Zip reads `.001` and continues through `.002` and `.003`. You should get:

```
solutions/A/data/...
solutions/A/work/*.pt
```

Then:

```powershell
cd solutions/A
python tools\verify_inputs.py --strict   # or reproduce.ps1 -Stage 00_verify_inputs
python check_reproduction.py             # 17/17 tables, 118/118 numbers
```

## Verify the archive

```powershell
Get-FileHash release\v1.0.0\apmcm-2026-data-and-weights-v1.0.0.zip.001 -Algorithm SHA256
Get-FileHash release\v1.0.0\apmcm-2026-data-and-weights-v1.0.0.zip.002 -Algorithm SHA256
Get-FileHash release\v1.0.0\apmcm-2026-data-and-weights-v1.0.0.zip.003 -Algorithm SHA256
```

Compare with `DATA_SHA256SUMS.txt`.

## Why not in git

The three files total 2.8 GiB; a git clone would carry them forever and GitHub rejects
individual files over 100 MB. They are Release assets, not repository objects.
