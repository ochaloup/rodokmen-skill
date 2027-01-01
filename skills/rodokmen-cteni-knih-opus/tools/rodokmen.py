#!/usr/bin/env python3
"""Rodokmen proti přečtené knize: každý náš zápis z knihy a každý další zápis našich rodin.

  rodokmen.py <precteno.tsv> --svazek vejprnice-01 --mista Vejprnice,Vochov [--vystup rodokmen.tsv]
  rodokmen.py --over rodokmen.tsv

Pouští se z kořene projektu (data/zaznamy.json, prepisy.json, osoby.py). Svazek je část pole `svazek` v zaznamy.json.
Řádky druhu „náš“: stejné datum / jiné datum / v knize chybí / snímek nečten. Řádky druhu „rodina“: zápisy knihy, kde je příjmení
předka z uvedených míst (hlavní osoba, nebo jen kmotr či svědek) a které v rodokmenu nejsou.
Sloupec `verdikt` vyplní čtenář NAD SNÍMKEM, nové spuštění vyplněné verdikty nechá. --over skončí chybou, dokud některý chybí.
"""
import argparse, csv, difflib, json, re, runpy, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from porovnej_jmena import DVOJICE, bez, kmen_volny, zapisy

ROZENA = re.compile(r"(?:rozen[áýa]|rodem|roz\.|rodné příjmení)(?: v textu)? „?([A-ZÁ-Ž][a-zá-ž]+)")
SLOUPCE = ["druh", "klic", "snimek", "datum", "nalez", "rodokmen", "kniha", "verdikt"]


def cti(soubor):
    with open(soubor, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE))


def iso(datum):
    m = re.search(r"(?:(\d+)\. ?)?(\d+)[./] ?(\d{4})", datum or "")
    return f"{m[3]}-{int(m[2]):02d}" + (f"-{int(m[1]):02d}" if m[1] else "") if m else ""


def cislo(snimek):
    m = re.match(r"\d+", str(snimek))
    return int(m[0]) if m else 0


def podoba(a, b):
    return difflib.SequenceMatcher(None, *(re.sub(r"[^a-z0-9]", "", bez(x)) for x in (a, b)), autojunk=False).ratio()


def over(soubor):
    chybi = [r for r in cti(soubor) if not r["verdikt"].strip()]
    for r in chybi:
        print(f"bez verdiktu: {r['druh']} {r['snimek']} {r['datum']} {r['klic']} ({r['nalez']})")
    print(f"bez verdiktu: {len(chybi)}")
    return 1 if chybi else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cteni", nargs="?")
    ap.add_argument("--svazek")
    ap.add_argument("--mista", default="")
    ap.add_argument("--vystup", default="rodokmen.tsv")
    ap.add_argument("--over")
    a = ap.parse_args()
    if a.over:
        return over(a.over)
    if not (a.cteni and a.svazek):
        ap.error("chybí čtení nebo --svazek")
    kniha = list(zapisy([a.cteni]))
    nase = [z for z in json.loads(Path("data/zaznamy.json").read_text(encoding="utf-8")) if a.svazek in str(z["svazek"])]
    prepisy = json.loads(Path("data/prepisy.json").read_text(encoding="utf-8"))
    if not nase:
        print(f"POZOR: v zaznamy.json není žádný zápis ze svazku „{a.svazek}“, zkontroluj název")
    ctene, pouzite, radky = {cislo(r["snimek"]) for r in kniha}, set(), []
    for z in nase:
        orig, den, sn = prepisy.get(z["klic"], {}).get("orig", ""), iso(z.get("datum")), cislo(z["snimek"])
        kand = sorted(((r["datum"] == den, podoba(orig, r["text"]), i) for i, r in enumerate(kniha)
                       if cislo(r["snimek"]) == sn and i not in pouzite), reverse=True)
        kand = [k for k in kand if k[1] >= 0.4]
        if not kand:
            nalez, r = ("v knize chybí" if sn in ctene else "snímek nečten"), {}
        else:
            stejne, _, i = max(kand, key=lambda k: k[1])
            r = kniha[i]
            pouzite.add(i)
            nalez = "stejné datum" if stejne else f"jiné datum: rodokmen {den or z.get('datum')}, kniha {r['datum']}"
        radky.append(dict(druh="náš", klic=z["klic"], snimek=r.get("snimek", sn), datum=r.get("datum", den), nalez=nalez,
                          rodokmen=orig, kniha=" | ".join(r[s] for s in ("osoby", "ostatni", "text")) if r else ""))
    mista = [bez(m.strip()) for m in a.mista.split(",") if m.strip()]
    rodiny = {}
    for k, o in runpy.run_path("data/osoby.py")["P"].items():
        if mista and any(m in bez(json.dumps(o, ensure_ascii=False, default=str)) for m in mista):
            for _, prijmeni in DVOJICE.findall(o["n"]):
                rodiny.setdefault(kmen_volny(prijmeni), set()).add(k)
    for i, r in enumerate(kniha):
        if i in pouzite:
            continue
        for misto, pole in (("hlavní osoba", "osoby"), ("kmotr, svědek nebo poznámka", "ostatni")):
            text = re.sub(r" ?\[\?\]", "", r[pole])
            prijmeni = [p for _, p in DVOJICE.findall(text)] + ROZENA.findall(text)
            nase_osoby = set().union(*(rodiny.get(kmen_volny(p), set()) for p in prijmeni))
            if nase_osoby:
                radky.append(dict(druh="rodina", klic=",".join(map(str, sorted(nase_osoby)[:6])), snimek=r["snimek"], datum=r["datum"],
                                  nalez=misto, rodokmen="", kniha=" | ".join(r[s] for s in ("obec", "osoby", "ostatni", "text"))))
                break
    stare = {}
    if Path(a.vystup).exists():
        stare = {(r["druh"], r["klic"], r["snimek"], r["datum"]): r["verdikt"] for r in cti(a.vystup)}
    with open(a.vystup, "w", encoding="utf-8", newline="") as h:
        h.write("\t".join(SLOUPCE) + "\n")
        for r in radky:
            r["verdikt"] = stare.get((r["druh"], r["klic"], str(r["snimek"]), r["datum"]), "")
            h.write("\t".join(re.sub(r"[\t\r\n]+", " / ", str(r[s])) for s in SLOUPCE) + "\n")
    pocty = {}
    for r in radky:
        n = (r["druh"], r["nalez"].split(":")[0])
        pocty[n] = pocty.get(n, 0) + 1
    for n, c in sorted(pocty.items()):
        print(f"{c:5}  {n[0]}: {n[1]}")
    for r in radky:
        if r["druh"] == "náš" and r["nalez"] != "stejné datum":
            print(f"  {r['klic']}: {r['nalez']}")
    print(f"→ {a.vystup}, bez verdiktu {sum(not r['verdikt'] for r in radky)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
