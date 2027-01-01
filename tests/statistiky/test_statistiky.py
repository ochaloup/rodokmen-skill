#!/usr/bin/env python3
"""Statistiky: pravděpodobné události se počítají, cizí datum v textu ne. Spuštění: python3 -I tests/statistiky/test_statistiky.py"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "rodokmen", "tools"))
import statistiky as s

DATA = [
    ("* 12. 3. 1873 Obec čp. 5", "*", date(1873, 3, 12)),
    ("nejspíš on: × 2. 5. 1750 Obec", "×", date(1750, 5, 2)),
    ("pravděpodobně * 5. 6. 1769 Obec", "*", date(1769, 6, 5)),
    ("1. × 31. 1. 1844 Obec", "×", date(1844, 1, 31)),
    ("× 2) 8. 10. 1888 Obec", "×", date(1888, 10, 8)),
    ("× 2. 4. 2. 1748 Obec", "×", date(1748, 2, 4)),
    ("× 1. 7. 1725 Obec", "×", date(1725, 7, 1)),
    ("* (pokřtěn) 6. 1. 1742 Obec", "*", date(1742, 1, 6)),
    ("* 3. 1. a pokřtěn 4. 1. 1739 Obec", "*", date(1739, 1, 4)),
    ("† 15. (?) 7. 1806 Obec", "†", date(1806, 7, 15)),
    ("* asi 1774 (18 let při sňatku 13. 2. 1792)", "*", None),
    ("† před 7/1688; otec ženicha při sňatku 26. 7. 1688", "†", None),
]
for fakt, znacka, cekam in DATA:
    f = s.first([fakt], znacka)
    assert f, fakt
    d = s.parse_date(f[0])
    assert (d and d[0]) == cekam, (fakt, d)

for fakt in ("nejspíš to není Anna * 1. 1. 1788 Obec", "otec † 3. 4. 1801 Obec", "děti: Jan * 1. 2. 1790"):
    assert not s.first([fakt], "*") and not s.first([fakt], "†"), fakt

assert s.first(["nejspíš † 1. 1. 1800", "† 2. 2. 1801"], "†")[0] == "† 2. 2. 1801", "jistý údaj má přednost"
print("OK")
