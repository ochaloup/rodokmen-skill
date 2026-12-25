#!/usr/bin/env python3
"""Příjmení proti sobě: v knize, proti ostatním knihám téže fary, podle domu a proti rodokmenu.

  porovnej_jmena.py <čtení.tsv> … [--fara <precteno.tsv> …] [--slovnik <jména místa.tsv>]
                   [--rodokmen data/osoby.py] [--vystup k_overeni.tsv]

Slovník (sloupce druh, podoba, varianty) platí jako další kniha fary, bere se z něj druh „příjmení“.
Čtení i --fara mají sloupce snimek, datum, obec, osoby, ostatni. Vypíše příjmení, která se mají ověřit NA SNÍMKU:
  kniha   v knize nejvýš 3×, o písmeno se liší od aspoň třikrát častějšího
  fara    v jiných knihách fary není, o písmeno se liší od příjmení, které tam je
  nové    v jiných knihách fary vůbec není
  dům     stejná ves, číslo domu a křestní jméno, jiné příjmení, a k tomu stejné jméno ženy nebo příjmení podobná
S --rodokmen vypíše i výskyty příjmení předků (včetně kmotrů a svědků). Nic neopravuje: shoda je podnět, ne důkaz.
"""
import argparse, collections, csv, difflib, itertools, re, runpy, unicodedata

VELKE = "A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ"
DVOJICE = re.compile(rf"([{VELKE}]\w+) ([{VELKE}]\w{{2,}})")
DUM = re.compile(r"\b(?:čp|č\. ?p)\.? ?(\d+)", re.I)


def bez(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


def kmen(s):
    return re.sub(r"(ova|ovi|ovou|ove|eho|emu|em|a|e|i|y|u)$", "", bez(s))


def kmen_volny(s):
    return re.sub(r"(ek|k)$", "", kmen(s)).replace("w", "v").replace("ie", "e")


def o_pismeno(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def zapisy(soubory):
    for f in soubory:
        with open(f, encoding="utf-8", newline="") as h:
            yield from csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE)


def jmena(r):
    return DVOJICE.findall(re.sub(r" ?\[\?\]", "", f"{r['osoby']} ; {r['ostatni']}"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cteni", nargs="+")
    ap.add_argument("--fara", nargs="+", default=[])
    ap.add_argument("--slovnik")
    ap.add_argument("--rodokmen")
    ap.add_argument("--vystup")
    a = ap.parse_args()
    kde, tvary, domy = collections.defaultdict(list), collections.defaultdict(collections.Counter), collections.defaultdict(
        lambda: collections.defaultdict(set))
    vse = list(zapisy(a.cteni))
    for r in vse:
        for kr, p in jmena(r):
            kde[kmen(p)].append(r["snimek"])
            tvary[kmen(p)][p] += 1
        ves, cislo = re.fullmatch(r"(.*?)(?: (\d+))?", r["obec"].strip()).groups()
        cisla = {cislo} if cislo else set(DUM.findall(r["ostatni"]))
        m = re.search(r"(?:matka|manželka): (\w+)", r["osoby"])
        zena = bez(m[1]) if m else ""
        if len(cisla) == 1 and ves:
            for kr, p in DVOJICE.findall(re.sub(r" ?\[\?\]", "", r["osoby"])):
                domy[ves, cisla.copy().pop(), bez(kr)][kmen(p)].add((p, r["snimek"], zena))
    fara, fara_tvar = collections.Counter(), {}
    for r in zapisy(a.fara):
        for _, p in jmena(r):
            fara[kmen(p)] += 1
            fara_tvar.setdefault(kmen(p), p)
    for r in zapisy([a.slovnik] if a.slovnik else []):
        if r["druh"] == "příjmení":
            fara[kmen(r["podoba"])] += 1
            fara_tvar.setdefault(kmen(r["podoba"]), r["podoba"])
    radky = []
    for k in sorted(kde):
        n, duvod, podobna = len(kde[k]), [], []
        blizka = [x for x in kde if n <= 3 and len(kde[x]) >= 3 * n and o_pismeno(k, x)]
        if blizka:
            duvod.append("kniha")
            podobna += [f"{tvary[x].most_common(1)[0][0]} {len(kde[x])}×" for x in blizka]
        if fara and not fara[k]:
            blizka = [x for x in fara if o_pismeno(k, x)]
            duvod.append("fara" if blizka else "nové")
            podobna += [f"{fara_tvar[x]} (fara {fara[x]}×)" for x in blizka]
        if duvod:
            radky.append(("+".join(duvod), tvary[k].most_common(1)[0][0], n, " ".join(dict.fromkeys(kde[k])), ", ".join(podobna[:8])))
    for (obec, cislo, kr), p in sorted(domy.items()):
        for x, y in itertools.combinations(sorted(p), 2):
            zeny = {z for *_, z in p[x]} & {z for *_, z in p[y]} - {""}
            if zeny or difflib.SequenceMatcher(None, x, y).ratio() >= .6:
                radky.append(("dům", f"{min(p[x])[0]} × {min(p[y])[0]}", len(p[x]) + len(p[y]),
                              " ".join(sorted({t[1] for t in p[x] | p[y]})),
                              f"{obec} {cislo}, {kr}" + (f", žena {', '.join(sorted(zeny))}" if zeny else "")))
    poradi = {"kniha+fara": 0, "fara": 1, "kniha": 2, "kniha+nové": 3, "dům": 4, "nové": 5}
    radky.sort(key=lambda r: (poradi[r[0]], bez(r[1])))
    text = "duvod\tprijmeni\tvyskytu\tsnimky\tpodobna\n" + "".join("\t".join(map(str, r)) + "\n" for r in radky)
    if a.vystup:
        open(a.vystup, "w", encoding="utf-8").write(text)
    else:
        print(text, end="")
    print(f"# příjmení {len(kde)}, k ověření {len(radky)}:", dict(collections.Counter(r[0] for r in radky)))
    if not fara:
        print("# bez --fara nebo --slovnik chybí nejúčinnější kontrola")
    if a.rodokmen:
        predci = collections.defaultdict(list)
        for c, o in runpy.run_path(a.rodokmen)["P"].items():
            j = re.sub(r"\(.*?\)|\?", "", o["n"]).split()
            if len(j) > 1:
                predci[kmen_volny(j[-1])].append(f"{c} {o['n']}")
        nalez = collections.defaultdict(list)
        for r in vse:
            for kr, p in jmena(r):
                nalez[kmen_volny(p)].append(f"{r['snimek']} {r['datum']} {r['obec']}: {kr} {p}")
        for k in sorted(predci):
            if len(k) > 2 and k in nalez:
                print(f"RODOKMEN {', '.join(predci[k][:3])}: {len(nalez[k])}×")
                print(*(f"    {x}" for x in nalez[k]), sep="\n")


if __name__ == "__main__":
    main()
