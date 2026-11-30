Supporting material — APMCM 2026 Problem A
==========================================

Paper: Aapmcm00000000.pdf
Team: apmcm00000000

What is here
------------
code/       every script that produced a number, table or figure in the paper
results/    the JSON/CSV written by those scripts; the paper quotes these values
tables/     LaTeX table sources used by paper/main.tex
figures/    the plotted PDFs used by paper/main.tex
paper/      paper/main.tex, its class and configuration, numbers.tex and the AI statement
tools/      numbers_check.py, the independent claim checker
verify_inputs.py       checks the five input folders against data_manifest.json
check_reproduction.py  checks regenerated tables and every numeric claim
reproduce.ps1          staged reproduction driver (Windows PowerShell)
requirements.txt       Python packages and versions
data_manifest.json     file counts, byte totals and tree hashes for the five inputs
expected_tables.sha256 hashes of the 17 shipped table files (CRLF normalised)

Required input data
-------------------
Put the official attachments under ./data with exactly this layout:

data/label information/            <- "Problem A Dataset 1/Dataset/label information"
data/post-disaster SAR images/     <- "Problem A Dataset 1/Dataset/post-disaster SAR images"
data/pre-disaster optical images/  <- "Problem A Dataset 2/Dataset/pre-disaster optical images"
data/public/                       <- "赛题中可能要用到的工具和数据（来自第三方平台）/A数据/公开数据"
data/aux/dem_tiles/                <- optional: Copernicus DEM tiles fetched by code/00e_fetch_dem.py

The first three folders are the contest attachments. data/public contains the
Copernicus DEM, OSM, WorldPop and Browser_images folders. The competition's
original raster data are not redistributed in this zip; this is why the five
folders have to be supplied separately.

Environment
-----------
Python 3.11.18 with the packages pinned in requirements.txt, and XeLaTeX from
MiKTeX 25.12. On Windows, run PowerShell from the folder that contains this
README.

Quick check (no retraining)
---------------------------
1. python verify_inputs.py --strict
2. powershell -ExecutionPolicy Bypass -File .\reproduce.ps1
3. python check_reproduction.py

Step 2 builds the cache from 3,000 GeoTIFFs, audits the data, builds the
population window, and regenerates all tables, numbers and the claim ledger
from the released results. It prints "All requested stages finished" and
returns 0 when every stage succeeds.

Full reproduction (retrain all fifteen members)
-----------------------------------------------
powershell -ExecutionPolicy Bypass -File .\reproduce.ps1 -Full

This adds the training stages: nine v1 members (early7, dual_concat and
dual_cross with seeds 2026, 2027 and 2028) and six v3 members (early7 and
dual_cross with the same seeds). Each member is trained with 40 epochs and
evaluated to work/p1_probs_<tag>.npz. On the reference machine (RTX 4060
Laptop, 8 GB) one member takes about 5-10 minutes, so the full run is about
1.1 GPU-hours. The trained weights are not included: six files of 18-22 MB
would exceed the 20 MB supporting-material limit. The paper's ensemble
section reports a fresh full retrain against the submitted values
(aggregate IoU 0.8447 vs 0.8413; Brier 0.01804 vs 0.01863) so the code path
is independently checkable.

Expected outputs
----------------
results/*.json           values quoted in the paper
REPRODUCTION_REPORT.md   independent full-run report (15 members, 14/17 shipped tables byte-identical)
paper/numbers.tex        355 macros defined; 225 referenced by the manuscript
tables/*.tex             17 shipped table sources
figures/*.pdf            13 figure PDFs (11 data figures, 2 schematics)

Known limits
------------
- The original contest rasters are not in the zip; supply the five folders above.
- Trained weights are not in the zip; -Full rebuilds them.
- The DEM mosaic is rebuilt from the official Copernicus tiles; the submitted
  mosaic differs by 2.25 m mean absolute height, and a sensitivity run in
  Appendix 13.6 shows the siting solution is unchanged.
