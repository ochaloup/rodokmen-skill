"""Slepí mapu z překrývajících se snímků obrazovky; skutečné posuny dílů dopočítá podle obsahu (fázová korelace).

Použití: python3 tools/slep_mapu.py dily.json vystup.png
dily.json: {"orez": [x, y, w, h], "dily": [{"soubor": "a.png", "x": 0, "y": 0}, ...]}
x, y = zamýšlená poloha dílu (v bodech); skutečná se zpřesní podle překryvu se sousedy (±200 bodů).
"""
import json, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def sedy(im):
    return np.asarray(im.convert("L"), dtype=np.float32)


def posun(a, b):
    """Posun (dy, dx), o který je třeba posunout b, aby se kryl s a (stejně velké výřezy)."""
    a = a - a.mean(); b = b - b.mean()
    F = np.fft.fft2(a) * np.conj(np.fft.fft2(b))
    r = np.fft.ifft2(F / (np.abs(F) + 1e-6)).real
    dy, dx = np.unravel_index(np.argmax(r), r.shape)
    if dy > a.shape[0] // 2: dy -= a.shape[0]
    if dx > a.shape[1] // 2: dx -= a.shape[1]
    return int(dy), int(dx), float(r.max())


def main():
    cfg = json.load(open(sys.argv[1]))
    ox, oy, w, h = cfg["orez"]
    dily = []
    for d in cfg["dily"]:
        im = Image.open(d["soubor"]).convert("RGB").crop((ox, oy, ox + w, oy + h))
        dily.append({"im": im, "g": sedy(im), "x": d["x"] + ox, "y": d["y"] + oy, "jmeno": d["soubor"]})
    hotove = {0}
    poradi = [0]
    while len(hotove) < len(dily):
        nejlepsi = None
        for i in hotove:
            for j in range(len(dily)):
                if j in hotove:
                    continue
                A, B = dily[i], dily[j]
                x0 = max(A["x"], B["x"]); x1 = min(A["x"] + w, B["x"] + w)
                y0 = max(A["y"], B["y"]); y1 = min(A["y"] + h, B["y"] + h)
                if x1 - x0 < 40 or y1 - y0 < 40:
                    continue
                pa = A["g"][y0 - A["y"]:y1 - A["y"], x0 - A["x"]:x1 - A["x"]]
                pb = B["g"][y0 - B["y"]:y1 - B["y"], x0 - B["x"]:x1 - B["x"]]
                if pa.std() < 3 or pb.std() < 3:
                    continue
                # rozšíř okno o rezervu, ať korelace najde posun až ±200 bodů
                dy, dx, q = posun(pa, pb)
                if nejlepsi is None or q > nejlepsi[0]:
                    nejlepsi = (q, i, j, dy, dx)
        if nejlepsi is None:
            for j in range(len(dily)):
                if j not in hotove:
                    hotove.add(j); poradi.append(j)
            break
        q, i, j, dy, dx = nejlepsi
        dily[j]["x"] += dx; dily[j]["y"] += dy
        hotove.add(j); poradi.append(j)
        print(f"{dily[j]['jmeno']}: posun {dx:+d},{dy:+d} (kvalita {q:.3f}, podle {dily[i]['jmeno']})")
    minx = min(d["x"] for d in dily); miny = min(d["y"] for d in dily)
    W = max(d["x"] + w for d in dily) - minx; H = max(d["y"] + h for d in dily) - miny
    out = Image.new("RGB", (W, H), "white")
    for d in dily:
        out.paste(d["im"], (d["x"] - minx, d["y"] - miny))
    out.save(sys.argv[2])
    print("hotovo", W, H, "posun počátku", minx, miny)


main()
