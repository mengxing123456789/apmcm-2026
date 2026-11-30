# Report on the Use of AI Tools

**Team** Capmcm00000000 · **Problem** C · **Competition** 2026 APMCM
**Document version** 1.0 · **Date** 2026-11-27

This document accompanies the submitted paper `Capmcm00000000.pdf`. It is the standalone
version of the report that also appears as Appendix 12.1 of the paper.

## 1. Tools used

| Tool | Version / route | Role |
|---|---|---|
| DeepSeek Harness (DSH) agent | local installation, 2026-11 | drafting, editing, code review, format checking |
| XeLaTeX (MiKTeX) | 25.12 | typesetting |
| Python | 3.11.18 (NumPy, pandas, SciPy, scikit-learn, statsmodels, SALib, Matplotlib) | all numerical computation and figures |

No other generative service produced text, images or numbers in the manuscript.

## 2. What the AI tools did

1. **Language editing.** Rewriting sentences for grammar, register and concision, and
   removing repetitive phrasing. The technical content, the modelling choices and the
   claims are the authors'.
2. **Code review.** Reading the analysis scripts for indexing errors, unit errors and
   silent fallbacks, and proposing patches that the authors inspected and ran.
3. **Format checking.** Verifying page limits, figure font sizes, reference style,
   header/footer form and cross-reference integrity against the official APMCM
   specification and template.
4. **Figure review.** Checking rendered figures for overlapping labels and clipped
   text; every figure was regenerated from the scripts and re-inspected.

## 3. What the AI tools did not do

- No numerical value in the paper was generated, estimated or "filled in" by a language
  model. Every number is emitted by a script in `code/` and stored in `results/`.
- No reference was invented. Every bibliography entry is a real, checkable publication
  or dataset with the access date recorded where it is a web resource.
- No experimental result was altered to look better. Negative results are reported as
  negative (see Section 2.4, 3.5 and 6.6 (unidentifiable detection model, non-anchored fidelity ladder, null hierarchical gain)).

## 4. Verification protocol

| Check | Result |
|---|---|
| Numeric claims re-derived from `results/*.json` | **332 claims, 0 mismatches** |
| Figures re-rendered from source data | **12 figures, 0 orphaned** |
| References cited in first-appearance order | pass |
| Body page count within the official limit | **23 pages** (limit 25, excludes summary and contents) |
| Chinese characters in body or figures | 0 |
| Personal identifying information | 0 |

The verification scripts are `code/verify_numbers.py` (numeric ledger) and
`code/05_figures.py` (figure regeneration).

## 5. Responsibility

The authors designed the models, chose the methods, ran every script, read every
output and take full responsibility for the content of the paper. AI output was treated
as a draft to be checked, not as an authority.
