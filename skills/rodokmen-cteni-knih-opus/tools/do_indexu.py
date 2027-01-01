#!/usr/bin/env python3
"""Hotové čtení do složky knihy v matriky-index: precteno.tsv a pole precteno_cele v kniha.yaml. Nic neodesílá.

  do_indexu.py <konečné.tsv> <worktree>/knihy/<archiv>/<kniha> --cetl "<model>/<effort> <datum>" [--necele 12,14R] [--presto]

Nejdřív vypíše, co správce indexu vrací: výklad v osobách a ostatních („nejspíš“, „týž jako“), dělicí znaménko nebo mezeru
u konce řádku „|“, chybějící doslovný text. Najde-li něco, nezapíše nic; po ruční kontrole --presto.
Řádky, které už kniha v indexu má, se nesmí ztratit ani změnit. --necele = snímky, ze kterých zápisy nejsou všechny.
"""
import argparse, collections, csv, re, sys
from pathlib import Path

SLOUPCE = "snimek datum typ obec osoby ostatni jistota cetl odkaz text".split()
VYKLAD = re.compile(r"nejspíš|pravděpodobně|zřejmě|patrně|\bsnad\b|\bmožná\b|\basi omyl|týž (?:muž|člověk|jako)|tatáž|totožn|"
                    r"viz zápis|náš předek|našeho rodokmenu", re.I)


def rozsahy(strany, necele):
    """{(číslo, strana)} → „3–5, 6L“; celý snímek má obě strany nebo číslo bez strany."""
    podle = collections.defaultdict(set)
    for s in strany:
        podle[int(re.match(r"\d+", s)[0])].add(s.lstrip("0123456789"))
    cele, ven = [], []
    for n, p in sorted(podle.items()):
        p = {x for x in p if str(n) not in necele and f"{n}{x}" not in necele}
        if p and ("" in p or {"L", "R"} <= p):
            if cele and cele[-1] == n - 1 and ven and isinstance(ven[-1], list):
                ven[-1][1] = n
            else:
                ven.append([n, n])
            cele.append(n)
        else:
            ven += [f"{n}{x}" for x in sorted(p)]
    return ", ".join(x if isinstance(x, str) else str(x[0]) if x[0] == x[1] else f"{x[0]}–{x[1]}" for x in ven)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cteni")
    ap.add_argument("kniha")
    ap.add_argument("--cetl", required=True)
    ap.add_argument("--necele", default="")
    ap.add_argument("--presto", action="store_true")
    a = ap.parse_args()
    radky = Path(a.cteni).read_text(encoding="utf-8").rstrip("\n").split("\n")
    if radky[0].split("\t") != SLOUPCE:
        sys.exit("sloupce mají být: " + " ".join(SLOUPCE))
    zapisy = list(csv.DictReader(radky, delimiter="\t", quoting=csv.QUOTE_NONE))
    nalezy = []
    for i, r in enumerate(zapisy, 2):
        if None in r or None in r.values() or not re.fullmatch(r"\d+[LR]?", r["snimek"]):
            sys.exit(f"řádek {i}: špatný počet sloupců nebo číslo snímku")
        for pole in ("osoby", "ostatni"):
            nalezy += [f"řádek {i} ({r['snimek']}) {pole}: výklad „{m[0]}“" for m in VYKLAD.finditer(r[pole])]
        if not r["text"].strip():
            nalezy.append(f"řádek {i} ({r['snimek']}): chybí doslovný text")
        if re.search(r"\s\||\|\s", r["text"]):
            nalezy.append(f"řádek {i} ({r['snimek']}): mezera u „|“")
        if re.search(r"\w[-=„¬]\|\w", r["text"]):
            nalezy.append(f"řádek {i} ({r['snimek']}): dělicí znaménko před „|“")
    cil, yaml = Path(a.kniha) / "precteno.tsv", Path(a.kniha) / "kniha.yaml"
    if not yaml.exists():
        sys.exit(f"chybí {yaml}")
    if cil.exists():
        ztracene = set(cil.read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]) - set(radky[1:])
        if ztracene:
            sys.exit(f"{len(ztracene)} řádků, které index už má, v čtení chybí nebo jsou jiné. Nic nezapsáno. Např.: {min(ztracene)[:160]}")
    print(*nalezy[:60], sep="\n")
    if nalezy and not a.presto:
        sys.exit(f"{len(nalezy)} míst k opravě, nic nezapsáno")
    necele = {x.strip() for x in a.necele.split(",") if x.strip()}
    typy = collections.defaultdict(set)
    for r in zapisy:
        typy[r["typ"]].add(r["snimek"])
    blok = "precteno_cele:\n" + "".join(f'  - snimky: "{rozsahy(s, necele)}"\n    typ: {t}\n    cetl: {a.cetl}\n'
                                        for t, s in sorted(typy.items()) if rozsahy(s, necele))
    cil.write_text("\n".join(radky) + "\n", encoding="utf-8", newline="\n")
    y = yaml.read_text(encoding="utf-8")
    if "precteno_cele:" in y:
        print("kniha.yaml už precteno_cele má, doplň ručně:\n" + blok)
    else:
        yaml.write_text(y.rstrip("\n") + "\n" + blok, encoding="utf-8", newline="\n")
        print(blok)
    print(f"zapsáno {len(zapisy)} zápisů. Strany bez zápisu v precteno_cele nejsou, prázdné doplň ručně.")


main()
