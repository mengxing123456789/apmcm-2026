Supporting material
===================

Software: Python 3.11, numpy, scipy, pandas, scikit-learn, statsmodels,
matplotlib, rasterio, shapely, pyshp, pymupdf, PyTorch (CUDA), pulp.
LaTeX: MiKTeX 25.12 with XeLaTeX.

Layout
------
code/     every script that produced a number in the paper
results/  the JSON/CSV each script wrote; the paper quotes these values
figures/  the plotted PDFs used in the paper

Reproduce
---------
Run the scripts in code/ in numeric order. Input data paths are read from
environment variables (see the top of 00_common.py); point them at the
official attachment directories before running.
