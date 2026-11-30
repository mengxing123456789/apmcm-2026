# -*- coding: utf-8 -*-
"""Which P1 checkpoints the downstream scripts ensemble.

V1_NINE  : nine checkpoints, BCE + Dice, uniformly shuffled batches (the first round).
V3_SIX   : six checkpoints, BCE + Tversky(alpha=0.7, beta=0.3) with water-weighted
           batches, selected on 0.5*aggregate IoU + 0.5*mean per-image IoU.  The
           false-positive weighting is the direction the measured failure implies:
           patches under one percent water over-predict area by a factor of 43.97.

Measured on the same 261 validation patches (A/results/p1_ensemble_v3.json):
    ens_v1_nine   agg 0.8370  mean 0.5617  tiny 0.1732  brier 0.01906
    ens_v3_all    agg 0.8414  mean 0.5678  tiny 0.1788  brier 0.01861
so ACTIVE is V3_SIX: better on all four summary metrics with three fewer members.
"""
V1_NINE = ["early7_s2026", "early7_s2027", "early7_s2028",
           "dual_concat_s2026", "dual_concat_s2027", "dual_concat_s2028",
           "dual_cross_s2026", "dual_cross_s2027", "dual_cross_s2028"]

V3_SIX = ["early7_s2026_v3", "early7_s2027_v3", "early7_s2028_v3",
          "dual_cross_s2026_v3", "dual_cross_s2027_v3", "dual_cross_s2028_v3"]

V2_FN = ["early7_s2026_v2", "early7_s2027_v2", "early7_s2028_v2"]

ACTIVE = V3_SIX
