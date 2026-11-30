# -*- coding: utf-8 -*-
"""Sequential P1 training queue."""
import subprocess, sys, os, time
PY = sys.executable
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
jobs = [
    ("early7", 2026, 30),
    ("sar1", 2026, 30),
    ("opt6", 2026, 30),
    ("dual_concat", 2026, 30),
    ("dual_cross", 2026, 30),
    ("dual_cross", 2027, 30),
    ("dual_cross", 2028, 30),
]
for variant, seed, epochs in jobs:
    tag = f"{variant}_s{seed}"
    out = os.path.join(A, "work", f"log_p1_{tag}.txt")
    if os.path.exists(os.path.join(A, "work", f"p1_{tag}_best.pt")):
        print("[queue] skip existing", tag, flush=True); continue
    print("[queue] start", tag, time.strftime("%H:%M:%S"), flush=True)
    with open(out, "w", encoding="utf-8") as f:
        r = subprocess.run([PY, os.path.join(A, "code", "01_p1_train.py"), "--variant", variant,
                            "--seed", str(seed), "--epochs", str(epochs), "--tag", tag],
                           stdout=f, stderr=subprocess.STDOUT)
    print("[queue] done", tag, r.returncode, time.strftime("%H:%M:%S"), flush=True)
print("[queue] ALL DONE", flush=True)
