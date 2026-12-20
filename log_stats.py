"""logs/pipeline.log faylından hesabat üçün rəqəmləri çıxarır: python -m src.log_stats"""
import re
import sys
from collections import Counter

from . import config as C

path = sys.argv[1] if len(sys.argv) > 1 else C.LOG_FILE
req = Counter()
retries = 0
longest = (0.0, "")
for line in open(path, encoding="utf-8"):
    m = re.search(r"REQUEST .* status=(\w+)", line)
    if m:
        req[m.group(1)] += 1
    m = re.search(r"RETRY .* wait=([\d.]+)s reason=(\w+)", line)
    if m:
        retries += 1
        w = float(m.group(1))
        if w > longest[0]:
            longest = (w, line.strip())
print(f"Cəmi sorğu: {sum(req.values())}")
for k, v in sorted(req.items()):
    print(f"  status {k}: {v}")
print(f"Təkrar cəhd (RETRY): {retries}")
print(f"Ən uzun gözləmə: {longest[0]:.2f}s")
print(f"  {longest[1]}")
