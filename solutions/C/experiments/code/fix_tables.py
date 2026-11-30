# -*- coding: utf-8 -*-
import re
from pathlib import Path

PAP = Path(r"solutions/C\paper")
for name in ["tab02.tex", "tab02b.tex", "tab06.tex", "tab08.tex", "tab_vocal.tex", "tab03.tex"]:
    p = PAP / name
    t = p.read_text(encoding="utf-8")
    t = t.replace(r"\footnotesize\\setlength{\\tabcolsep}{2.5pt}\n\\begin{tabular}",
                  "\\footnotesize\n\\setlength{\\tabcolsep}{2.5pt}\n\\begin{tabular}")
    t = t.replace(r"\footnotesize\\setlength{\\tabcolsep}{2.5pt}\n\\begin{tabular}",
                  "\\footnotesize\n\\setlength{\\tabcolsep}{2.5pt}\n\\begin{tabular}")
    p.write_text(t, encoding="utf-8", newline="\n")
    print(name, "ok")
