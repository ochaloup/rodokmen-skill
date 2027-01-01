#!/usr/bin/env python3
"""Vlastní jména v polích obec, osoby a ostatni proti doslovnému přepisu téhož zápisu.

  porovnej_pole.py <čtení.tsv> [--pole obec,ostatni] [--prah 0.6] [--vystup k_overeni.tsv]

Vypíše slova s velkým písmenem, kterým v poli `text` nic není podobné: doplněná obec, svědek nebo světec odjinud. Staré psaní
převádí jen hrubě (cz → č, w → v, g → j), proto je výpis podnět, ne důkaz. Stejná dvojice se vypíše jednou s počtem.
Obec z okraje nebo oddílu v textu být nemusí; ověř ji podle místa v knize. Dělej před zkouškou naslepo.
"""
import argparse, collections, csv, difflib, re, unicodedata

ZAMENY = (("tsch", "c"), ("sch", "s"), ("ss", "s"), ("cz", "c"), ("rz", "r"), ("w", "v"), ("g", "j"), ("y", "i"), ("au", "ou"),
          ("th", "t"), ("ck", "k"), ("ph", "f"), ("x", "ks"), ("qu", "kv"))


def holy(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
    for z, na in ZAMENY:
        s = s.replace(z, na)
    return re.sub(r"(.)\1", r"\1", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cteni")
    ap.add_argument("--pole", default="obec,ostatni")
    ap.add_argument("--prah", type=float, default=.6)
    ap.add_argument("--vystup")
    a = ap.parse_args()
    nalezy, zapisu = collections.defaultdict(list), 0
    with open(a.cteni, encoding="utf-8", newline="") as h:
        for r in csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE):
            if not r["text"]:
                continue
            zapisu += 1
            slova = re.findall(r"\w+", holy(r["text"].replace("|", "")) + " " + holy(r["text"].replace("|", " ")))
            slova = {s for s in slova if len(s) > 1}
            for pole in a.pole.split(","):
                for s in set(re.findall(r"\b[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w{2,}", r[pole])):
                    h1 = holy(s)
                    shoda = max((difflib.SequenceMatcher(None, h1[:len(t) + 2], t).ratio() for t in slova), default=0)
                    if shoda < a.prah:
                        nalezy[pole, s].append(r["snimek"])
    radky = [f"{p}\t{s}\t{len(k)}\t{' '.join(k[:12])}" for (p, s), k in sorted(nalezy.items(), key=lambda x: (x[0][0], len(x[1]), x[0][1]))]
    if a.vystup:
        open(a.vystup, "w", encoding="utf-8", newline="\n").write("pole\tslovo\tpočet\tsnímky\n" + "\n".join(radky) + "\n")
    else:
        print(*radky, sep="\n")
    print(f"{zapisu} zápisů, {len(radky)} různých slov k ověření")


main()
