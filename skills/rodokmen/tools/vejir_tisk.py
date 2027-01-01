#!/usr/bin/env python3
"""Vějíř předků k tisku na 4 listy A3 (slepí se do A1): ovál přes celý papír, místo jen pro známé předky, co největší písmo.
Použití: vejir_tisk.py <out_dir> [--generace N] [--na-vysku]
  --generace N   nejstarší generace na plakátu (výchozí osoba je 0); méně generací = větší písmo
  --na-vysku     listy na výšku (výchozí naležato)
  --bez-png      jen PDF
Výstup: vejir_A3_4listy.pdf (doma, 100 %), vejir_A1.pdf (tiskárna), PNG 300 dpi (je-li pdftoppm).
Vyžaduje knihovnu reportlab (reference/web.md → Vějíř jako plakát). Pro méně než 6 generací slouží fan_chart.py."""
import importlib.util, math, os, re, shutil, subprocess, sys, tempfile

if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
try:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
except ImportError:
    sys.exit("CHYBA: chybí knihovna reportlab – instalace je v reference/web.md, Vějíř jako plakát.")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1])
MAXG = int(sys.argv[sys.argv.index("--generace") + 1]) if "--generace" in sys.argv else 99
# úzké písmo s českými znaky: Regular, Bold, Italic, BoldItalic; první nalezená sada
MAC, WIN = "/System/Library/Fonts/Supplemental/Arial", "C:/Windows/Fonts/"
SADY = [["/usr/share/fonts/truetype/liberation/LiberationSansNarrow-" + s + ".ttf" for s in ("Regular", "Bold", "Italic", "BoldItalic")],
        [MAC + s + ".ttf" for s in (" Narrow", " Narrow Bold", " Narrow Italic", " Narrow Bold Italic")],
        [WIN + s + ".TTF" for s in ("ARIALN", "ARIALNB", "ARIALNI", "ARIALNBI")],
        ["/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed" + s + ".ttf" for s in ("", "-Bold", "-Oblique", "-BoldOblique")],
        [MAC + s + ".ttf" for s in ("", " Bold", " Italic", " Bold Italic")],
        [WIN + s + ".ttf" for s in ("arial", "arialbd", "ariali", "arialbi")]]
SADA = next((s for s in SADY if all(map(os.path.exists, s))), None)
if not SADA:
    sys.exit("CHYBA: nenašel jsem písmo (Liberation Sans Narrow, Arial, DejaVu Sans) – doplň cestu do SADY.")
for styl, soubor in zip(("Regular", "Bold", "Italic", "BoldItalic"), SADA):
    pdfmetrics.registerFont(TTFont(styl, soubor))

# Rozměry v mm. Okraj listu 5 mm tiskárny netisknou, sousední listy se o 10 mm překrývají.
NA_VYSKU = "--na-vysku" in sys.argv
LIST_W, LIST_H = (297, 420) if NA_VYSKU else (420, 297)
OKRAJ, PREKRYV = 5, 10
OKNO_W, OKNO_H = LIST_W - 2 * OKRAJ, LIST_H - 2 * OKRAJ
W, H = 2 * OKNO_W - PREKRYV, 2 * OKNO_H - PREKRYV
A, B, TVAR = W / 2 - 1, H / 2 - 1, 2.3
KRUHY = [0, 15, 27, 39, 52, 66]   # střed a generace 1–4
R4 = KRUHY[-1]
STROP = {1: 4.8, 2: 4.8, 3: 4.6, 4: 4.2, 5: 5, 6: 4.6, 7: 4.2, 8: 3.8, 9: 3.5, 10: 3.2, 11: 3, 12: 2.8, 13: 2.6}


def nacti_vejir():
    """Osoby (i s opakovanými větvemi), barvy a zápis let z fan_chart.py; ten při načtení rovnou kreslí a končí."""
    tmp = tempfile.mkdtemp(prefix="vejir-")
    hrefs = os.path.join(tmp, "h.json")
    with open(hrefs, "w") as f:
        f.write("{}")
    argv, sys.argv = sys.argv, ["fan_chart.py", os.path.join(tmp, "v.svg"), "--web", hrefs]
    spec = importlib.util.spec_from_file_location("fan_chart", os.path.join(ROOT, "tools", "fan_chart.py"))
    fc = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(fc)
    except SystemExit:
        pass
    sys.argv = argv
    shutil.rmtree(tmp)
    return fc


fc = nacti_vejir()
P, gen = fc.P, fc.gen


def sirka(text, font):
    return pdfmetrics.stringWidth(text, font, 1)


def pravdepodobny(k):
    return P[k].get("st") in ("prob", "mh")


def rozlozeni(k):
    """Možné zápisy osoby: seznam řádků, řádek = [(text, font)]; druhá hodnota = šířka při písmu 1 mm."""
    jmeno = re.sub(r"\s*\(manželka [^)]*\)", "", P[k]["n"])
    roky = fc.years(P[k].get("y"))
    tucne, tenke = ("BoldItalic", "Italic") if pravdepodobny(k) else ("Bold", "Regular")
    r, vysledek = [(roky, tenke)] if roky else [], []
    slova = jmeno.split(" ")
    for i in range(1, len(slova) + 1):
        casti = [[(" ".join(c), tucne)] for c in (slova[:i], slova[i:]) if c]
        vysledek.append(casti[:-1] + [casti[-1] + ([("  ", tenke)] + r if r else [])])
        if r:
            vysledek.append(casti + [r])
    return [(v, max(sum(sirka(t, f) for t, f in radek) for radek in v)) for v in vysledek]


def spojeny(k):
    return all(k >> d in P for d in range(gen(k)))


lide = {k for k in P if 1 <= gen(k) <= MAXG and P[k].get("st") != "unk" and spojeny(k)}
lide |= {k >> d for k in lide for d in range(1, gen(k))}
MAXG = max(map(gen, lide), default=0)
if MAXG < 5:
    sys.exit(f"Rodokmen má jen {MAXG + 1} generací – na plakát použij tools/fan_chart.py.")
VNEJSI = range(5, MAXG + 1)
PORADI = sorted(lide, reverse=True)
ZAPIS = {k: rozlozeni(k) for k in lide}
RADKY = {k: [(len(v), w) for v, w in ZAPIS[k]] for k in lide}


def rodice(k):
    return [c for c in (2 * k, 2 * k + 1) if c in lide]


KONCOVI = {k for k in lide if not rodice(k)}


def okraj(fi):
    return (abs(math.sin(fi) / A) ** TVAR + abs(math.cos(fi) / B) ** TVAR) ** (-1 / TVAR)


def polomer(q, fi):
    return R4 + (okraj(fi) - R4) * q


def potreba(pismo, hloubky, smer):
    """Úhel, který každá osoba potřebuje při daném písmu, i se svými předky; t[1] je součet."""
    q = {5: 0.0}
    for g in VNEJSI:
        q[g + 1] = q[g] + hloubky[g]
    t = {}
    for k in PORADI:
        g = gen(k)
        if g < 5:
            vlastni = (min(w for n, w in RADKY[k] if n <= 3) * 2.6 + 1.5) / KRUHY[g]
        elif k in KONCOVI:
            misto = (1 - q[g]) * (smer[k] - R4) - 1.4
            vlastni = min((n * pismo + 0.2) / max(5, smer[k] - 1 - w * pismo) * max(1, w * pismo / max(misto, 1)) ** 3 for n, w in RADKY[k])
        else:
            delka = smer[k] - R4
            misto = hloubky[g] * delka - 1.4
            n = min((n for n, w in RADKY[k] if w * pismo <= misto), default=None)
            if n is None:
                n = 3 * (min(w for _, w in RADKY[k]) * pismo / max(misto, 1)) ** 3
            vlastni = (n * pismo + 0.2) / (R4 + q[g] * delka + 0.7)
        t[k] = max(vlastni, t.get(2 * k, 0) + t.get(2 * k + 1, 0))
    t[1] = sum(t[c] for c in rodice(1))
    return t


def uhly(t):
    """Od spodního středu po směru hodin: otcova strana vlevo, matčina vpravo. Úhel 0 = nahoru."""
    vysledek = {}

    def rozdel(k, a, w):
        vysledek[k] = (a, a + w)
        soucet = sum(t[c] for c in rodice(k))
        for c in rodice(k):
            dil = w * t[c] / soucet
            rozdel(c, a, dil)
            a += dil

    rozdel(1, math.pi, 2 * math.pi)
    return vysledek


def nejlepsi_hloubky(pismo, hloubky, smer):
    c = potreba(pismo, hloubky, smer)[1]
    for krok in (0.02, 0.008):
        zmena = True
        while zmena:
            zmena = False
            for a in VNEJSI:
                for b in VNEJSI:
                    if a != b and hloubky[a] - krok >= 0.02:
                        nove = {**hloubky, a: hloubky[a] - krok, b: hloubky[b] + krok}
                        e = potreba(pismo, nove, smer)[1]
                        if e < c - 1e-6:
                            hloubky, c, zmena = nove, e, True
    return hloubky


def najdi_rozvrzeni():
    hloubky = {g: 1 / len(VNEJSI) for g in VNEJSI}
    smer = {k: (A + B) / 2 for k in lide}
    lo, hi, vysledek = 0.6, 5.0, None
    for _ in range(9):
        pismo = (lo + hi) / 2
        nove = nejlepsi_hloubky(pismo, hloubky, smer)
        smer = {k: okraj((a + b) / 2) for k, (a, b) in uhly(potreba(pismo, nove, smer)).items()}
        t = potreba(pismo, nove, smer)
        if t[1] <= 2 * math.pi:
            lo, hloubky, vysledek = pismo, nove, uhly(t)
        else:
            hi = pismo
    if not vysledek:
        sys.exit("CHYBA: tolik předků se na A1 čitelně nevejde – omez je přepínačem --generace.")
    return lo, hloubky, vysledek


ZAKLAD, HLOUBKY, UHLY = najdi_rozvrzeni()
Q = {5: 0.0}
for _g in VNEJSI:
    Q[_g + 1] = min(1.0, Q[_g] + HLOUBKY[_g])


def barva(k):
    g = gen(k)
    if g <= 2:
        return fc.SIDE_COL[(k >> (g - 1)) & 1]
    c = fc.mix(fc.BASE[k >> (g - 3)], min(0.74, fc.LIGHT.get(g, 1)))
    return fc.mix(c, 0.35) if pravdepodobny(k) else c


def vyber(k, vyska, misto, strop):
    """Zápis s největším písmem; při shodě ten s více řádky (kratší)."""
    s, _, radky, w = max((round(min(strop, vyska / len(v), misto / w), 3), len(v), i, w) for i, (v, w) in enumerate(ZAPIS[k]))
    return s, ZAPIS[k][radky][0], w


VELIKOSTI = {}


def priprav():
    """Pole a texty všech osob: (barva, obrys, text). Obrys jsou body, text = (druh, velikost, řádky, poloha)."""
    pole = []
    for k in sorted(lide):
        g = gen(k)
        a, b = UHLY[k]
        stred = (a + b) / 2
        kroky = [a + (b - a) * i / max(2, int((b - a) * 90)) for i in range(max(2, int((b - a) * 90)) + 1)]
        if g < 5:
            r0, r1 = KRUHY[g], KRUHY[g + 1]
            rs = (r0 + r1) / 2
            s, radky, _ = vyber(k, (r1 - r0 - 1.5) / 1.08, (b - a) * (r0 + 2) - 2, STROP[g])
            obrys = [(r1, x) for x in kroky] + [(r0, x) for x in reversed(kroky)]
            text = ("oblouk", s, radky, (rs, stred))
        else:
            r0, r1, konec = polomer(Q[g], stred), polomer(Q[g + 1], stred), okraj(stred)
            misto = (konec if k in KONCOVI else r1) - r0 - 1.4
            s, radky, w = vyber(k, (b - a) * (r0 + 0.7) - 0.2, misto, STROP.get(g, 2.6))
            zacatek = r0
            if k in KONCOVI and s < ZAKLAD:   # linie tu končí: jméno smí ven, kde je pole širší
                s, i = max((min(ZAKLAD, misto / w, (konec - 1 - 0.2 / (b - a)) / (len(v) / (b - a) + w)), -i) for i, (v, w) in enumerate(ZAPIS[k]))
                radky, w = ZAPIS[k][-i]
                zacatek = max(r0, (len(radky) * s + 0.2) / (b - a) - 0.7)
            r1 = max(r1, zacatek + 1.4 + w * s)
            if r1 > konec + 0.05 or len(radky) * s > (b - a) * (zacatek + 0.8):
                sys.exit(f"CHYBA: osoba {k} ({P[k]['n']}) se nevejde do svého pole")
            q1 = (r1 - R4) / (konec - R4)
            obrys = [(polomer(q1, x), x) for x in kroky] + [(polomer(Q[g], x), x) for x in reversed(kroky)]
            text = ("paprsek", s, radky, ((zacatek + r1) / 2 if zacatek > r0 else (r0 + r1) / 2, stred))
        VELIKOSTI.setdefault(g, []).append(s)
        pole.append((barva(k), obrys, text))
    return pole


POLE = priprav()


def bod(r, fi):
    return W / 2 + r * math.sin(fi), H / 2 + r * math.cos(fi)


def radek_rovne(c, radek, s, y):
    x = -sum(sirka(t, f) for t, f in radek) * s / 2
    for t, f in radek:
        c.setFont(f, s * mm)
        c.drawString(x * mm, y * mm, t)
        x += sirka(t, f) * s


def radek_oblouk(c, radek, s, r, stred, dole):
    smer = -1 if dole else 1
    fi = stred - smer * sum(sirka(t, f) for t, f in radek) * s / 2 / r
    for t, f in radek:
        c.setFont(f, s * mm)
        for z in t:
            d = sirka(z, f) * s
            x, y = bod(r, fi + smer * d / 2 / r)
            c.saveState()
            c.translate(x * mm, y * mm)
            c.rotate(-math.degrees(fi + smer * d / 2 / r) + (180 if dole else 0))
            c.drawString(-d / 2 * mm, 0, z)
            c.restoreState()
            fi += smer * d / r


def text(c, x, y, s, t, font="Regular", barva_="#3B2E22", zarovnani="l"):
    c.setFillColor(HexColor(barva_))
    c.setFont(font, s * mm)
    {"l": c.drawString, "r": c.drawRightString}[zarovnani](x * mm, y * mm, t)


def popisky(c):
    cfg = fc.WEBCFG
    prvni, _, zbytek = cfg.get("nazev", "Rodokmen").partition(" ")
    text(c, 4, H - 18, 17, prvni, "Bold")
    if zbytek:
        text(c, 4, H - 31, min(11, 120 / sirka(zbytek, "Bold")), zbytek, "Bold", "#6B5A48")
    osob = len({k for k in fc.VLASTNI if k in lide})
    text(c, W - 4, H - 12, 6, f"{osob} známých předků", "Bold", zarovnani="r")
    text(c, W - 4, H - 19, 5, f"{MAXG + 1} generací", barva_="#6B5A48", zarovnani="r")
    for i, r in enumerate(("Od středu ven je každé pole", "o generaci starší.", "Vlevo otcova strana,", "vpravo matčina.")):
        text(c, W - 4, H - 28 - i * 5, 4, r, barva_="#6B5A48", zarovnani="r")
    rody = [(k, fc.LINES[k][0]) for k in range(8, 16) if k in fc.LINES]
    for i, (k, jm) in enumerate(rody):
        vpravo, y = k >= 12, 5 + (3 - i % 4) * 9
        c.setFillColor(HexColor(fc.BASE[k]))
        c.roundRect((W - 10 if vpravo else 4) * mm, (y - 1) * mm, 6 * mm, 6 * mm, 1 * mm, stroke=0, fill=1)
        text(c, W - 13 if vpravo else 13, y, 5.5, jm, "Bold", zarovnani="r" if vpravo else "l")
    text(c, 4, 47, 4, "Tučně: doložený předek", "Bold")
    text(c, 4, 41.5, 4, "Kurzívou a světleji: pravděpodobný", "BoldItalic")
    text(c, W - 4, 47, 4, "≈ přibližný rok, ? nejistý údaj", zarovnani="r")


def plakat(c):
    c.setLineJoin(1)
    for b, obrys, _ in POLE:
        p = c.beginPath()
        for i, (r, fi) in enumerate(obrys):
            x, y = bod(r, fi)
            (p.lineTo if i else p.moveTo)(x * mm, y * mm)
        p.close()
        c.setFillColor(HexColor(b))
        c.setStrokeColor(HexColor("#FFFFFF"))
        c.setLineWidth(0.18 * mm)
        c.drawPath(p, stroke=1, fill=1)
    c.setFillColor(HexColor("#1F1A15"))
    for _, _, (druh, s, radky, (r, fi)) in POLE:
        fi %= 2 * math.pi
        n = len(radky)
        if druh == "oblouk":
            dole = math.pi / 2 < fi < 3 * math.pi / 2
            for i, radek in enumerate(radky):
                od_stredu = ((n - 1) / 2 - i) * s * 1.08
                radek_oblouk(c, radek, s, r - od_stredu + 0.35 * s if dole else r + od_stredu - 0.35 * s, fi, dole)
        else:
            x, y = bod(r, fi)
            c.saveState()
            c.translate(x * mm, y * mm)
            c.rotate(90 - math.degrees(fi) + (180 if fi > math.pi else 0))
            for i, radek in enumerate(radky):
                radek_rovne(c, radek, s, ((n - 1) / 2 - i) * s - 0.27 * s)
            c.restoreState()
    c.setFillColor(HexColor("#5B4A3A"))
    c.circle(W / 2 * mm, H / 2 * mm, KRUHY[1] * mm, stroke=0, fill=1)
    jmena = (fc.WEBCFG.get("vychozi_osoby") or {}).get("jmena") or [P[1]["n"]]
    s = min(5.5, 21 / len(jmena))
    c.setFillColor(HexColor("#FFF8EE"))
    c.saveState()
    c.translate(W / 2 * mm, H / 2 * mm)
    for i, jm in enumerate(jmena):
        radek_rovne(c, [(jm, "Bold")], s, ((len(jmena) - 1) / 2 - i) * s * 1.1 - 0.33 * s)
    c.restoreState()
    popisky(c)


def znacky(c):
    """Krátké rysky na středu překryvu: tady se horní list ořízne."""
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(0.15 * mm)
    for x0, y0, x1, y1 in ((W / 2, 0, W / 2, 1), (W / 2, H - 1, W / 2, H), (0, H / 2, 1, H / 2), (W - 1, H / 2, W, H / 2)):
        c.line(x0 * mm, y0 * mm, x1 * mm, y1 * mm)


os.makedirs(OUT, exist_ok=True)
nazev = f"{fc.WEBCFG.get('nazev', 'Rodokmen')} – vějíř předků"
a3, a1 = os.path.join(OUT, "vejir_A3_4listy.pdf"), os.path.join(OUT, "vejir_A1.pdf")
c = canvas.Canvas(a3, pagesize=(LIST_W * mm, LIST_H * mm), pageCompression=1)
c.setTitle(nazev)
for radek in (0, 1):
    for sloupec in (0, 1):
        x, y = sloupec * (OKNO_W - PREKRYV), (1 - radek) * (OKNO_H - PREKRYV)
        p = c.beginPath()
        p.rect(OKRAJ * mm, OKRAJ * mm, OKNO_W * mm, OKNO_H * mm)
        c.clipPath(p, stroke=0, fill=0)
        c.translate((OKRAJ - x) * mm, (OKRAJ - y) * mm)
        plakat(c)
        znacky(c)
        c.showPage()
c.save()
A1_W, A1_H = (594, 841) if NA_VYSKU else (841, 594)
c = canvas.Canvas(a1, pagesize=(A1_W * mm, A1_H * mm), pageCompression=1)
c.setTitle(nazev)
c.translate((A1_W - W) / 2 * mm, (A1_H - H) / 2 * mm)
plakat(c)
c.showPage()
c.save()
if "--bez-png" in sys.argv:
    pass
elif shutil.which("pdftoppm"):
    subprocess.run(["pdftoppm", "-r", "300", "-png", a3, os.path.join(OUT, "vejir_A3_300dpi")], check=True)
else:
    print("PNG nevytvořeny (chybí pdftoppm z balíku poppler) – k tisku stačí PDF.")

print(f"{len(lide)} polí, {MAXG + 1} generací, cílové nejmenší písmo {ZAKLAD:.2f} mm = {ZAKLAD * 72 / 25.4:.1f} b.")
for g, v in sorted(VELIKOSTI.items()):
    v.sort()
    print(f"generace {g:2}: {len(v):4} osob, písmo nejmenší {v[0] * 72 / 25.4:4.1f} b., střední {v[len(v) // 2] * 72 / 25.4:4.1f} b.")
