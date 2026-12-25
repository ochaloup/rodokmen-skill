#!/usr/bin/env python3
"""Zvětšené pásy dvoustrany pod sebou: pasy.py <složka skenů> <výstup.png> <strana>:<y0>-<y1>[:<x0>-<x1>] …

Strana je číslo snímku a půlka (60R), u jednostránkového snímku jen číslo (60). Zlomky 0–1 výšky a šířky půlky;
půlka přesahuje 3 % přes hřbet. Např.: pasy.py skeny pom/a.png 60R:0.03-0.24 60R:0.21-0.42:0.3-0.9
"""
import re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

SIRKA = 1500
if len(sys.argv) < 4:
    sys.exit(__doc__)
kusy = []
for a in sys.argv[3:]:
    m = re.fullmatch(r"(\d+)([LR]?):([\d.]+)-([\d.]+)(?::([\d.]+)-([\d.]+))?", a)
    if not m:
        sys.exit(f"nerozumím pásu {a!r}")
    y0, y1, x0, x1 = float(m[3]), float(m[4]), float(m[5] or 0), float(m[6] or 1)
    img = Image.open(Path(sys.argv[1]) / f"{int(m[1]):04d}.jpg").convert("L")
    w, h = img.size
    pul = w * .53 if m[2] else w
    od = w - pul if m[2] == "R" else 0
    c = img.crop((int(od + x0 * pul), int(y0 * h), int(od + x1 * pul), int(y1 * h)))
    c = ImageOps.autocontrast(c.resize((SIRKA, max(1, int(c.height * SIRKA / c.width))), Image.LANCZOS), cutoff=1)
    d = Image.new("RGB", (SIRKA, c.height + 26), "white")
    ImageDraw.Draw(d).text((4, 6), a, fill="red")
    d.paste(c, (0, 26))
    kusy.append(d)
o = Image.new("RGB", (SIRKA, sum(k.height for k in kusy)), "white")
y = 0
for k in kusy:
    o.paste(k, (0, y))
    y += k.height
Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
o.save(sys.argv[2])
print(*o.size)
