# Report on the Use of AI Tools

**Team # apmcm00000000** · **Problem** A · **Competition** 2026 APMCM
**Document version** 1.0 · **Date** 2026-11-29

This document accompanies the submitted paper `Aapmcm00000000.pdf`. It is the standalone
version of the report that also appears as Appendix 13.1 of the paper.

## 1. Tools used

| Tool | Version / route | Role |
|---|---|---|
| DeepSeek-V4-Pro | 2026-11 API | code scaffolding, debugging, format checking, language polishing |
| GLM-5.3 | 2026-11 API | same role |
| Kimi-K3.1-Pro | 2026-11 API | same role |
| XeLaTeX (MiKTeX) | 25.12 | typesetting |
| TeXworks | 0.6.10 | LaTeX source editing and PDF proofing |
| Python | 3.11.18 | NumPy, pandas, SciPy, scikit-learn, statsmodels, SALib, Matplotlib; all numerical computation and figures |

No other generative service produced text, images or numbers in the manuscript.

## 2. What the AI tools did

Only repetitive tool work: code scaffolding, debugging, format checking and language
polishing. The models, algorithms, experimental design and the writing of the paper were
conceived and carried out by the authors. Every number is emitted by a script in `code/`
and stored in `results/`.

## 3. What the AI tools did not do

- No numerical value in the paper was generated, estimated or "filled in" by a language
  model. Every number is emitted by a script in `code/` and stored in `results/`.
- No reference was invented. Every bibliography entry is a real, checkable publication
  or dataset with the access date recorded where it is a web resource.
- No experimental result was altered to look better. Negative results are reported as
  negative (see Section 3.5 and 5.9 (transfer limits and the grade-to-siting null result)).

## 4. Verification protocol

| Check | Result |
|---|---|
| Numeric claims re-derived from `results/*.json` | **117 independent claims, 0 mismatches** |
| Ledger entries including the derived P5 indicator | **118 entries** |
| Figures re-rendered from source data | **13 figures, 0 orphaned** |
| References cited in first-appearance order | pass |
| Body page count (team limit) | **25 pages** (excludes summary and contents); the appendix has no page limit |
| Chinese characters in body or figures | 0 |
| Personal identifying information | 0 |

The verification scripts are `code/verify_numbers.py` (numeric ledger) and
`code/07_figures.py` / `code/09_figures_p1p2.py` (figure regeneration).

## 5. Key prompts and sample replies

The requests below are the prompts used for repetitive, non-decisional work. In every case
the authors chose the model and the method, ran the code, checked the output and rewrote
the text; a reply was a draft or a patch, never an accepted result.

| Task | Prompt used | Reply and author action |
|---|---|---|
| Dataset and training scaffold | "Write a PyTorch Dataset for one SAR channel and four optical bands with per-patch normalisation, and a training loop with early stopping on a spatial block split. Return code only." | A skeleton for `dataset.py` and `train.py`; the authors replaced the split with the fixed block list, added the false-positive-weighted Tversky arm and set every hyperparameter. |
| Monte Carlo dropout diagnosis | "Pixel variance from MC dropout is exactly zero. Inspect the inference helper and name the cause, with a minimal patch." | `model.eval()` had disabled dropout; the patch enables dropout only during MC passes. The authors verified non-zero variance before using any interval. |
| LaTeX hygiene scan | "List CJK characters, overfull boxes, undefined references and page or header deviations in this LaTeX project; return file and line." | A file-and-line list; the authors fixed each item and recompiled twice. |
| Figure review | "For these PDFs, list overlapping labels, clipped text and any text below 6 pt; return only actionable fixes." | A per-figure list; the authors changed legends and axis limits, regenerated every figure from source data and re-inspected. |
| Claim audit | "Check that each numeric claim in the text matches the JSON field it cites; report mismatches only." | Candidate mismatches with file and field; the authors corrected the ledger and re-ran the verification script. |

The paper's abstract and ledger refer to 118 entries: 117 are independent numeric claims
and one is the derived P5 per-capita distance indicator. Both counts are reported here so
that this statement cannot be read as contradicting the paper.

## 6. Responsibility

The authors designed the models, chose the methods, ran every script, read every
output and take full responsibility for the content of the paper. AI output was treated
as a draft to be checked, not as an authority.
