#!/usr/bin/env python3
"""Čísla, která jdou v knize popořadě (ohledací listy, pořadová čísla zápisů), proti datům.

  poradi.py <čtení.tsv> … [--vzor "ohledací list č\\. ?(\\d+)"] [--tolerance 3] [--mezery]

Číslují-li se listy za celou faru, dej najednou všechny její knihy. V každém roce najde nejdelší řadu, kde číslo s datem neklesá,
a vypíše zápisy, které se od ní liší o víc než toleranci: špatně přečtené číslo, den nebo měsíc, někdy chyba písaře. --mezery vypíše i chybějící čísla
(možný vynechaný zápis). O každém rozhodne snímek.
"""
import argparse, bisect, collections, csv, re


def kostra(cisla):
    """Indexy nejdelší neklesající podposloupnosti."""
    konce, kde, pred = [], [], []
    for i, c in enumerate(cisla):
        j = bisect.bisect_right(konce, c)
        konce[j:j + 1], kde[j:j + 1] = [c], [i]
        pred.append(kde[j - 1] if j else -1)
    i, ven = kde[-1] if kde else -1, set()
    while i >= 0:
        ven.add(i)
        i = pred[i]
    return ven


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cteni", nargs="+")
    ap.add_argument("--vzor", default=r"(?:ohledací list|úmrtní list)[^;]*?č\. ?(\d+)")
    ap.add_argument("--tolerance", type=int, default=3)
    ap.add_argument("--mezery", action="store_true")
    a = ap.parse_args()
    roky, bez = collections.defaultdict(list), 0
    for f in a.cteni:
        with open(f, encoding="utf-8", newline="") as h:
            for r in csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE):
                m = re.search(a.vzor, r["ostatni"])
                if m and re.fullmatch(r"\d{4}-\d\d-\d\d", r["datum"]):
                    roky[r["datum"][:4]].append((r["datum"], int(m[1]), r["snimek"], r["osoby"][:60]))
                else:
                    bez += 1
    mimo = 0
    for rok, z in sorted(roky.items()):
        z.sort()
        k = kostra([x[1] for x in z])
        for i, (datum, c, snimek, osoby) in enumerate(z):
            if i in k:
                continue
            lo = max((z[j][1] for j in k if j < i), default=1)
            hi = min((z[j][1] for j in k if j > i), default=10 ** 6)
            if c < lo - a.tolerance or c > hi + a.tolerance:
                mimo += 1
                print(f"{datum}\tč. {c}\tčekáno {lo}–{hi if hi < 10 ** 6 else "konec"}\t{snimek}\t{osoby}")
        if a.mezery:
            jsou = {x[1] for x in z}
            print(f"{rok}: chybí", *sorted(set(range(1, max(jsou) + 1)) - jsou))
    print(f"mimo pořadí {mimo} z {sum(map(len, roky.values()))}, bez čísla nebo celého data {bez}")


main()
