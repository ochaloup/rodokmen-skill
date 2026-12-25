#!/usr/bin/env python3
"""Evidence čtení knih po snímcích: data/vytezovani/snimky.tsv (jeden řádek = jeden snímek). Spouštěj z kořene projektu.

  stav.py najdi [archiv/kniha …] [--zapis]     co na disku přibylo: nové snímky, lepší rozlišení, sousedé useknutých zápisů
  stav.py nastav <archiv/kniha> <snímky> klíč=hodnota …     např. nastav vca/abc 4-32,40 stav=přečteno postup=B/0.1.0
  stav.py napln <archiv/kniha> <precteno.tsv> [--cetl text] [klíč=hodnota …]     počty zápisů z hotového čtení;
                                               klíče se nastaví jen snímkům, na kterých nějaký zápis je
  stav.py over [archiv/kniha <precteno.tsv>]   nesrovnalosti v evidenci, s precteno.tsv i proti skutečnému čtení
  stav.py knihy                                přehled knih spočítaný ze snímků

Snímky knihy leží v <OCR_PRACE nebo ~/matriky-ocr>/<archiv>/<kniha>/skeny/NNNN.jpg. Nic nestahuje a snímky nemění.
"""
import collections, csv, datetime, hashlib, os, re, sys
from pathlib import Path

SOUBOR = Path("data/vytezovani/snimky.tsv")
PRACE = Path(os.environ.get("OCR_PRACE") or Path.home() / "matriky-ocr")
SLOUPCE = ["kniha", "snimek", "soubor", "rozmer", "otisk", "stav", "zapisu", "precteno", "postup", "navazuje",
           "rodokmen", "index", "mapa", "poznamka"]
STAVY = ["nový", "strojově", "přečteno", "zkontrolováno", "zapsáno"]
MIMO = ["číst znovu", "vyřazeno"]
MENITELNE = {"stav", "zapisu", "precteno", "postup", "navazuje", "rodokmen", "index", "mapa", "poznamka"}


def nacti():
    if not SOUBOR.exists():
        return {}
    with open(SOUBOR, encoding="utf-8", newline="") as f:
        return {(r["kniha"], int(r["snimek"])): r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}


def uloz(data):
    SOUBOR.parent.mkdir(parents=True, exist_ok=True)
    tmp = SOUBOR.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(SLOUPCE) + "\n")
        for k in sorted(data):
            f.write("\t".join(re.sub(r"\s+", " ", str(data[k].get(s) or "")) for s in SLOUPCE) + "\n")
    os.replace(tmp, SOUBOR)


def rozmer(p):
    from PIL import Image
    with Image.open(p) as i:
        return i.size


def plocha(r):
    a = re.findall(r"\d+", r.get("rozmer") or "")
    return int(a[0]) * int(a[1]) if len(a) == 2 else 0


def rozsah(s):
    out = []
    for c in s.split(","):
        a, _, b = c.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def cislo(snimek):
    m = re.match(r"0*(\d+)", snimek)
    return int(m[1]) if m else None


def pocty(precteno, cetl=""):
    c = collections.Counter()
    with open(precteno, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if cetl in (r.get("cetl") or "") and cislo(r["snimek"]):
                c[cislo(r["snimek"])] += 1
    return c


def priprav_zmeny(argy):
    z = {}
    for a in argy:
        k, je, v = a.partition("=")
        if not je or k not in MENITELNE:
            sys.exit(f"neznámý údaj {a!r}; jde měnit: {', '.join(sorted(MENITELNE))}")
        z[k] = v
    if "stav" in z and z["stav"] not in STAVY + MIMO:
        sys.exit(f"neznámý stav {z['stav']!r}; možnosti: {', '.join(STAVY + MIMO)}")
    if z.get("stav") in MIMO and not z.get("poznamka"):
        sys.exit(f"stav „{z['stav']}“ potřebuje důvod: poznamka=…")
    if z.get("stav") in ("přečteno", "zkontrolováno", "zapsáno"):
        z.setdefault("precteno", datetime.date.today().isoformat())
    return z


def najdi(argy):
    zapis = "--zapis" in argy
    knihy = [a for a in argy if a != "--zapis"] or sorted(
        f"{p.parent.parent.name}/{p.parent.name}" for p in PRACE.glob("*/*/skeny"))
    data, nove, lepsi, zmena, soused = nacti(), [], [], [], []
    for kn in knihy:
        slozka = PRACE / kn / "skeny"
        if not slozka.is_dir():
            sys.exit(f"{slozka} neexistuje")
        for p in sorted(slozka.glob("*.jpg")):
            if not p.stem.isdigit():
                print("nečíslovaný soubor, vynechán:", p)
                continue
            n, r = int(p.stem), data.get((kn, int(p.stem)))
            otisk = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
            if r and r["otisk"] == otisk:
                continue
            w, h = rozmer(p)
            zaklad = {"soubor": str(p), "rozmer": f"{w}x{h}", "otisk": otisk}
            if not r:
                nove.append((kn, n))
                if zapis:
                    data[kn, n] = dict(zaklad, kniha=kn, snimek=n, stav="nový")
            elif w * h > plocha(r):
                lepsi.append((kn, n, r["rozmer"], f"{w}x{h}", r["stav"]))
                if zapis:
                    if r["stav"] not in ("nový", "vyřazeno"):
                        r["poznamka"] = f"lepší rozlišení ({r['rozmer']} → {w}x{h}), dřív: {r['stav']}; {r['poznamka']}"
                        r["stav"] = "číst znovu"
                    r.update(zaklad)
            else:
                zmena.append((kn, n, r["rozmer"], f"{w}x{h}"))
    mnozina = set(nove) | {x[:2] for x in lepsi}
    for (kn, n), r in sorted(data.items()):
        for m in re.findall(r"\d+", r.get("navazuje") or ""):
            if (kn, int(m)) in mnozina and (kn, n) not in mnozina:
                soused.append((kn, n, int(m)))
                if zapis and r["stav"] not in ("nový", "vyřazeno"):
                    r["poznamka"] = f"přibyl snímek {m}, dočíst useknutý zápis, dřív: {r['stav']}; {r['poznamka']}"
                    r["stav"] = "číst znovu"
    for nazev, x in (("Nové snímky", nove), ("Lepší rozlišení", lepsi), ("Stejný nebo menší, ale jiný obrázek (nemění se)", zmena),
                     ("Dočíst useknutý zápis (přibyl soused)", soused)):
        print(f"{nazev}: {len(x)}")
        for kn, sk in sorted(collections.Counter(y[0] for y in x).items()):
            print(f"  {kn}: {sk}  ", ", ".join(str(y[1]) for y in x if y[0] == kn)[:300])
    if zapis:
        uloz(data)
        print("zapsáno do", SOUBOR)


def nastav(argy):
    kn, sn, z, data = argy[0], rozsah(argy[1]), priprav_zmeny(argy[2:]), nacti()
    chybi = [n for n in sn if (kn, n) not in data]
    for n in sn:
        if (kn, n) in data:
            data[kn, n].update(z)
    uloz(data)
    print(f"{kn}: změněno {len(sn) - len(chybi)}" + (f", v evidenci nejsou: {chybi}" if chybi else ""))


def napln(argy):
    cetl = argy.pop(argy.index("--cetl") + 1) if "--cetl" in argy else ""
    argy = [a for a in argy if a != "--cetl"]
    kn, c, z, data = argy[0], pocty(argy[1], cetl), priprav_zmeny(argy[2:]), nacti()
    if not any(k[0] == kn for k in data):
        sys.exit(f"{kn} v evidenci není, nejdřív: stav.py najdi {kn} --zapis")
    prazdne = []
    for (k, n), r in data.items():
        if k == kn and c[n]:
            r.update(z, zapisu=c[n])
        elif k == kn and r["stav"] != "vyřazeno" and r["zapisu"] == "":
            prazdne.append(n)
    uloz(data)
    mimo = sorted(n for n in c if (kn, n) not in data)
    print(f"{kn}: {sum(c.values())} zápisů na {len(c)} snímcích")
    print("bez zápisu, stav nezměněn (prázdná strana = nastav zapisu=0 s poznámkou):", sorted(prazdne))
    if mimo:
        print("zápisy ze snímků, které v evidenci nejsou:", mimo)


def over(argy):
    data, chyb = nacti(), 0
    c = pocty(argy[1]) if len(argy) > 1 else None
    for (kn, n), r in sorted(data.items()):
        if argy and kn != argy[0]:
            continue
        p, hotovo = [], r["stav"] in ("zkontrolováno", "zapsáno")
        if hotovo and r["zapisu"] == "":
            p.append("hotový bez počtu zápisů")
        if hotovo and r["zapisu"] == "0" and not r["poznamka"]:
            p.append("nula zápisů bez vysvětlení v poznámce")
        if r["stav"] == "zapsáno" and not all(r[k] for k in ("rodokmen", "index", "mapa")):
            p.append("zapsáno, ale chybí údaj rodokmen, index nebo mapa (netýká se = „ne“)")
        if r["stav"] in MIMO and not r["poznamka"]:
            p.append(f"„{r['stav']}“ bez důvodu")
        if not Path(r["soubor"]).exists():
            p.append("soubor na disku není")
        if c is not None and hotovo and int(r["zapisu"] or 0) != c[n]:
            p.append(f"evidence má {r['zapisu'] or '–'} zápisů, čtení {c[n]}")
        if p:
            chyb += 1
            print(kn, n, "; ".join(p))
    print("nesrovnalostí:", chyb)
    sys.exit(1 if chyb else 0)


def knihy(_):
    k = collections.defaultdict(collections.Counter)
    for (kn, _n), r in nacti().items():
        k[kn][r["stav"]] += 1
        k[kn]["zápisů"] += int(r["zapisu"] or 0)
    hotove = 0
    print("kniha\thotovo\tsnímků\tzápisů\tstavy")
    for kn, c in sorted(k.items()):
        n = sum(c[s] for s in STAVY + ["číst znovu"])
        ok = n > 0 and c["zapsáno"] == n
        hotove += ok
        print(kn, "ano" if ok else "ne", n, c["zápisů"],
              ", ".join(f"{s} {c[s]}" for s in STAVY + MIMO if c[s]), sep="\t")
    print(f"hotové knihy: {hotove} z {len(k)}")


if __name__ == "__main__":
    prikazy = {"najdi": (najdi, 0), "nastav": (nastav, 3), "napln": (napln, 2), "over": (over, 0), "knihy": (knihy, 0)}
    if len(sys.argv) < 2 or sys.argv[1] not in prikazy or len(sys.argv) - 2 < prikazy[sys.argv[1]][1]:
        sys.exit(__doc__)
    prikazy[sys.argv[1]][0](sys.argv[2:])
