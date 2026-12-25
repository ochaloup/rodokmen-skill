#!/usr/bin/env python3
"""Zkouška naslepo: náhodné zápisy přečte někdo nový bez našich poznámek.

  zkouska.py priprav <konečné.tsv> <složka> <částí> <zápisů v části>     složky zk_1 … se seznam.tsv (strana, pořadí)
  zkouska.py porovnej <konečné.tsv> <cteni.tsv> …                        rozdíly; o každém rozhodne snímek

cteni.tsv: strana poradi datum obec osoby ostatni doslova. Pořadí je pořadí řádků téže strany v konečném čtení.
"""
import collections, csv, difflib, random, re, sys, unicodedata
from pathlib import Path


def nacti(f):
    with open(f, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE))


def holy(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())


def priprav(konec, slozka, casti, kolik):
    poradi, vse = collections.Counter(), []
    for r in nacti(konec):
        poradi[r["snimek"]] += 1
        vse.append((r["snimek"], poradi[r["snimek"]]))
    casti, kolik = int(casti), int(kolik)
    if casti * kolik > len(vse):
        sys.exit(f"kniha má jen {len(vse)} zápisů")
    vyber = sorted(random.sample(range(len(vse)), casti * kolik))
    for i in range(casti):
        d = Path(slozka) / f"zk_{i + 1}"
        d.mkdir(parents=True, exist_ok=True)
        if (d / "seznam.tsv").exists():
            sys.exit(f"{d}/seznam.tsv už existuje")
        (d / "seznam.tsv").write_text("strana\tporadi\tzapisu_na_strane\n" + "".join(
            f"{vse[j][0]}\t{vse[j][1]}\t{poradi[vse[j][0]]}\n" for j in vyber[i * kolik:(i + 1) * kolik]), encoding="utf-8")
        print(d)


def porovnej(konec, *cteni):
    strany, n, neshod = collections.defaultdict(list), 0, 0
    for r in nacti(konec):
        strany[r["snimek"]].append(r)
    cisty = lambda s: re.sub(r"[\s/|„:.,\-=—“\"]|\[\?\]", "", s)
    for f in cteni:
        for q in nacti(f):
            r, d = strany[q["strana"]][int(q["poradi"]) - 1], []
            n += 1
            if q["datum"] != r["datum"]:
                d.append(f"DATUM {q['datum']} × {r['datum']}")
            if holy(q["obec"]) != holy(r["obec"]):
                d.append(f"OBEC {q['obec']} × {r['obec']}")
            nase = [holy(w)[:5] for w in re.findall(r"\w+", r["osoby"] + " " + r["ostatni"])]
            jm = [w for w in dict.fromkeys(re.findall(r"\b[^\W\d_a-záčďéěíňóřšťúůýž]\w+", q["osoby"] + " " + q["ostatni"]))
                  if len(w) > 2 and not difflib.get_close_matches(holy(w)[:5], nase, 1, .79)]
            if jm:
                d.append("JMÉNA " + ", ".join(jm))
            c = [x for x in re.findall(r"\d+", q["ostatni"]) if x not in re.findall(r"\d+", r["ostatni"] + r["text"])]
            if c:
                d.append("ČÍSLA " + ", ".join(c))
            s = difflib.SequenceMatcher(None, cisty(q["doslova"]), cisty(r["text"]), autojunk=False).ratio()
            if s < .86:
                d.append(f"TEXT {s:.2f}")
            if d:
                neshod += 1
                print(f"{q['strana']}/{q['poradi']} {r['datum']} {'; '.join(d)}\n   zkouška: {q['osoby']} | {q['ostatni']}\n   naše:    {r['osoby']} | {r['ostatni']}")
    print(f"zápisů {n}, s rozdílem {neshod}")


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "priprav":
        priprav(*sys.argv[2:])
    elif len(sys.argv) > 3 and sys.argv[1] == "porovnej":
        porovnej(*sys.argv[2:])
    else:
        sys.exit(__doc__)
