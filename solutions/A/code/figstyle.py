# -*- coding: utf-8 -*-
"""Shared figure style for APMCM 2026 (Problems A and C).

Why this exists
---------------
The official rules forbid any Chinese character anywhere in the paper, figures
included, and require a readable font (11-12 pt body). Figures that are drawn
wider than the text column get shrunk by LaTeX, so a 10 pt label can end up at
6 pt on paper. This module fixes three things at once:

  1. every string that reaches the canvas goes through ``en()``, which refuses
     CJK and fails loudly instead of silently shipping Chinese into the PDF;
  2. the canvas is sized to the real text width (455.24 pt for apmcmthesis,
     measured from the compiled class), so ``width=\\linewidth`` scales 1:1 and
     the point sizes below are the point sizes on paper;
  3. one palette and one font stack, so A and C look like the same paper.

Usage
-----
    import figstyle as FS
    FS.apply()                       # once, at the top of a plotting script
    fig, ax = FS.fig(1.0, 0.62)      # width in fractions of \\linewidth
    ...
    FS.save(fig, "figures/fig01_flow.pdf")   # also writes a 200 dpi PNG

Text width facts (measured, not assumed)
----------------------------------------
apmcmthesis.cls geometry: top=26.4mm bottom=26.4mm left=31.8mm right=31.8mm
on A4 (210mm). Text width = 210 - 2*31.8 = 146.4mm = 415.0pt.
The compiled class reports \textwidth = 415.0pt; the earlier 455.24pt figure
belongs to swmcmthesis (25mm margins) and must NOT be used here.
"""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import rcParams  # noqa: E402

# ---------------------------------------------------------------- geometry
TEXT_WIDTH_PT = 415.0          # apmcmthesis text width, A4 with 31.8mm margins
TEXT_WIDTH_IN = TEXT_WIDTH_PT / 72.27
FULL = TEXT_WIDTH_IN           # width=\linewidth

# ---------------------------------------------------------------- palette
# Colour-blind safe, prints well in greyscale, no pure red/green pairs.
C = {
    "ink":    "#1a1a1a",
    "muted":  "#6b6b6b",
    "grid":   "#d9d9d9",
    "blue":   "#2c6fbb",
    "orange": "#e08214",
    "green":  "#3f8f5b",
    "purple": "#7b5aa6",
    "brown":  "#8c5a2b",
    "cyan":   "#3aa6b9",
    "grey":   "#9a9a9a",
}
CYCLE = [C["blue"], C["orange"], C["green"], C["purple"], C["brown"], C["cyan"], C["grey"]]

_CJK = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef]")


def en(s: str) -> str:
    """Return ``s`` unchanged, or raise if it contains CJK / fullwidth punctuation.

    Every axis label, tick label, legend entry, title and annotation must pass
    through here. Raising is deliberate: a silent Chinese label costs the whole
    paper a disqualification, while a raised exception costs five minutes.
    """
    if not isinstance(s, str):
        return s
    hit = _CJK.findall(s)
    if hit:
        raise ValueError(f"CJK text would reach the canvas: {hit!r} in {s!r}")
    return s


def apply() -> None:
    rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 8.0,
        "axes.titlesize": 9.0,
        "axes.labelsize": 8.5,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "figure.titlesize": 9.5,
        "axes.edgecolor": C["ink"],
        "axes.labelcolor": C["ink"],
        "text.color": C["ink"],
        "xtick.color": C["ink"],
        "ytick.color": C["ink"],
        "axes.linewidth": 0.7,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 2.6,
        "ytick.major.size": 2.6,
        "grid.color": C["grid"],
        "grid.linewidth": 0.5,
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "legend.borderaxespad": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 120,
        "savefig.dpi": 200,
        "savefig.bbox": "standard",   # 'tight' would change the physical width
        "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42,           # TrueType, so fonts stay selectable+embedded
        "ps.fonttype": 42,
        "axes.prop_cycle": matplotlib.cycler(color=CYCLE),
        "lines.linewidth": 1.1,
        "lines.markersize": 3.2,
        "patch.linewidth": 0.6,
        "errorbar.capsize": 2.0,
    })


def fig(wfrac: float = 1.0, aspect: float = 0.62, **kw):
    """Figure whose width is ``wfrac`` of the text column and height=aspect*width."""
    w = FULL * wfrac
    return plt.subplots(figsize=(w, w * aspect), **kw)


def save(fig, path: str | Path, png: bool = True) -> Path:
    """Save as PDF (vector, embedded TrueType) and optionally a 200 dpi PNG.

    A path without a suffix becomes ``<path>.pdf``: matplotlib would otherwise fall
    back to PNG and the LaTeX figure would silently go missing.
    """
    p = Path(path)
    if not p.suffix:
        p = p.with_suffix(".pdf")
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p)
    if png:
        fig.savefig(p.with_suffix(".png"))
    plt.close(fig)
    return p


def panel(ax, letter: str, x: float = -0.14, y: float = 1.06) -> None:
    """Panel tag '(a)' at the top-left, in the same weight as the caption label."""
    ax.text(x, y, en(letter), transform=ax.transAxes, fontsize=8.5,
            fontweight="bold", va="bottom", ha="left")


def note(ax, text: str, loc: str = "upper left", **kw) -> None:
    """Small explanatory note inside the axes (kept at 7 pt, never smaller)."""
    pos = {"upper left": (0.02, 0.97, "left", "top"),
           "upper right": (0.98, 0.97, "right", "top"),
           "lower left": (0.02, 0.03, "left", "bottom"),
           "lower right": (0.98, 0.03, "right", "bottom")}[loc]
    ax.text(pos[0], pos[1], en(text), transform=ax.transAxes, fontsize=7.0,
            color=C["muted"], ha=pos[2], va=pos[3], **kw)


def bar_labels(ax, bars, fmt: str = "{:.2f}", dy: float = 0.01, fs: float = 7.0) -> None:
    """Value labels above bars, sized so they never drop below 7 pt on paper."""
    ymax = ax.get_ylim()[1]
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + dy * ymax, en(fmt.format(h)),
                ha="center", va="bottom", fontsize=fs, color=C["ink"])


# ---------------------------------------------------------------- greyscale safety
# A vision review of the smoke set rejected every figure whose series differed by
# colour alone, and rejected every figure whose legend sat on top of the data.
# These two helpers make the compliant choice the easy one.
_STYLES = [
    ("-",  "o"),
    ("--", "s"),
    ("-.", "^"),
    ("-",  "D"),
    (":",  "v"),
    ("--", "P"),
]


def series(ax, x, y, i: int, label: str, color: str | None = None, **kw):
    """Plot series ``i`` so that colour, line style and marker all change together.

    Greyscale printing collapses a colour-only encoding; varying three channels at
    once keeps the series apart on a laser printer and for a colour-blind reader.
    """
    ls, mk = _STYLES[i % len(_STYLES)]
    opts = dict(color=color or CYCLE[i % len(CYCLE)], ls=ls, marker=mk,
                markevery=max(1, len(x) // 8), ms=3.0, lw=1.1, label=en(label))
    opts.update(kw)
    return ax.plot(x, y, **opts)[0]


def legend_below(ax, ncol: int = 3, y: float = -0.30, **kw):
    """Legend under the axes, where it cannot cover a curve.

    ``fig_qa`` flags any legend placed over the plotted region, so the default
    location is deliberately outside the data area.
    """
    opts = dict(loc="upper center", bbox_to_anchor=(0.5, y), ncol=ncol,
                frameon=False, fontsize=7.5)
    opts.update(kw)
    return ax.legend(**opts)


def check_cjk_in_figure(fig) -> list[str]:
    """Collect every text object that would put CJK on the canvas."""
    bad = []
    for t in fig.findobj(matplotlib.text.Text):
        s = t.get_text()
        if s and _CJK.search(s):
            bad.append(s)
    return bad
